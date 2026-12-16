"""Verified TeamPlayer MCP boundary; credentials and upstream errors never become facts."""

import asyncio
import json
import math
import os
import re
from collections.abc import Callable
from contextlib import asynccontextmanager
from urllib.parse import urlsplit

import httpx2
from mcp import Client
from mcp.client.streamable_http import streamable_http_client
from mcp.shared.exceptions import MCPError
from mcp.types import CONNECTION_CLOSED, REQUEST_TIMEOUT

from orchestrator.adapters.bounded_process import run_command
from orchestrator.process_lock import check_ownership


class TeamPlayerError(RuntimeError):
    """Fixed safe code only: no upstream messages, response bodies, URLs or headers."""

    def __init__(self, code, *, current_version=None, operation=None, attempts=1):
        super().__init__(code)
        self.current_version = current_version if type(current_version) is int else None
        self.operation, self.attempts = operation, attempts

    def diagnostic(self, operation, run_id):
        if str(self) == "TEAMPLAYER_READ_BUDGET_EXHAUSTED":
            category = "transient"
            action = "Restore TeamPlayer connectivity, then repeat the read for this run."
        elif str(self) in {"TEAMPLAYER_WRITE_OUTCOME_UNKNOWN", "TEAMPLAYER_SYNC_OUTCOME_UNKNOWN",
                           "TEAMPLAYER_SYNC_DEADLINE"}:
            category = "unknown_outcome"
            action = "Read the board version and recorded intent before retrying this operation."
        else:
            category = "permanent"
            action = "Check permissions, request and current board state before retrying."
        return dict(code=str(self), category=category, operation=operation, run_id=run_id,
                    tool=self.operation, attempts=self.attempts, next_action=action)


MAX_RESPONSE_BYTES = 16 * 1024 * 1024
READ_TOOLS = frozenset({"get_me", "list_projects", "list_epics", "list_tasks", "get_task"})


class OperatorHeaders:
    """Explicit operator argv/env names; never serialize credential values or run a shell."""

    def __init__(self, *, command=(), bearer_env=None):
        if (
            not isinstance(command, tuple)
            or len(command) > 128
            or any(not isinstance(a, str) or not a or "\x00" in a or len(a) > 4096 for a in command)
            or (
                bearer_env is not None
                and (
                    not isinstance(bearer_env, str)
                    or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", bearer_env)
                )
            )
            or (command and bearer_env is not None)
        ):
            raise TeamPlayerError("TEAMPLAYER_AUTH_CONFIG_INVALID")
        self._command, self._bearer_env = command, bearer_env

    def __call__(self):
        try:
            if self._bearer_env:
                return {"Authorization": "Bearer " + os.environ[self._bearer_env]}
            if self._command:
                result = run_command(self._command, capture_output=True, check=True, timeout=20)
                headers = json.loads(result.stdout)
                if not isinstance(headers, dict) or not all(
                    isinstance(k, str) and isinstance(v, str) for k, v in headers.items()
                ):
                    raise ValueError
                return headers
            return {}
        except Exception:
            raise TeamPlayerError("TEAMPLAYER_AUTH_UNAVAILABLE") from None


@asynccontextmanager
async def teamplayer_connection(
    endpoint: str, headers: Callable, *, timeout_seconds=20, writable=False
):
    """Only an operator supplies this endpoint/provider; no implicit connection or runtime start."""
    try:
        parsed = urlsplit(endpoint)
        if (
            not parsed.hostname
            or parsed.username
            or parsed.password
            or parsed.query
            or parsed.fragment
            or (
                parsed.scheme != "https"
                and not (
                    parsed.scheme == "http" and parsed.hostname in {"127.0.0.1", "localhost", "::1"}
                )
            )
            or type(writable) is not bool
            or type(timeout_seconds) is not int
            or not 1 <= timeout_seconds <= 120
        ):
            raise ValueError
    except Exception:
        raise TeamPlayerError("TEAMPLAYER_CONNECTION_CONFIG_INVALID") from None
    consumer_error = None
    try:
        # No token in URL or repr/model/state/log; refresh provider runs on each new connection.
        private_headers = headers()
        async with httpx2.AsyncClient(headers=private_headers, timeout=timeout_seconds) as http:
            async with Client(
                streamable_http_client(
                    endpoint, http_client=http, max_sse_event_size=MAX_RESPONSE_BYTES
                ),
                mode="legacy",
                read_timeout_seconds=timeout_seconds,
            ) as client:
                adapter_type = TeamPlayerMCPWriter if writable else TeamPlayerMCPAdapter
                adapter = adapter_type(client, private_values=tuple(private_headers.values()),
                                       timeout_seconds=timeout_seconds)
                await adapter.verify_catalog()
                if writable:
                    adapter.verify_write_catalog()
                # Close the transport normally before propagating a consumer's
                # failure; it must not become a false connection outage.
                try:
                    yield adapter
                except Exception as error:
                    consumer_error = error
    except TeamPlayerError:
        raise
    except Exception:
        raise TeamPlayerError("TEAMPLAYER_CONNECTION_FAILED") from None
    if consumer_error is not None:
        private_values = tuple(private_headers.values()) + tuple(
            value[7:] for value in private_headers.values() if value.startswith("Bearer ")
        )
        if any(value and value in str(consumer_error) for value in private_values):
            raise TeamPlayerError("TEAMPLAYER_CONSUMER_FAILED") from None
        raise consumer_error


class TeamPlayerMCPAdapter:
    def __init__(self, client, *, private_values=(), timeout_seconds=20):
        if (type(timeout_seconds) not in (int, float) or not math.isfinite(timeout_seconds)
                or not 0 < timeout_seconds <= 120):
            raise TeamPlayerError("TEAMPLAYER_CONNECTION_CONFIG_INVALID")
        self.timeout_seconds = timeout_seconds
        self._client = client
        self._private_values = tuple(v for v in private_values if v) + tuple(
            v[7:] for v in private_values if v.startswith("Bearer ") and len(v) > 7
        )

    def redact_text(self, value):
        for secret in sorted(self._private_values, key=len, reverse=True):
            value = value.replace(secret, "[REDACTED]")
        return value

    async def _request(self, name, call, *, writing=False):
        # Only transport failures on reads can consume the two retry delays.
        delays = () if writing else (0.25, 0.75)
        for attempt in range(len(delays) + 1):
            try:
                async with asyncio.timeout(self.timeout_seconds):
                    return await call()
            except (TimeoutError, ConnectionError, httpx2.TimeoutException,
                    httpx2.NetworkError, httpx2.RemoteProtocolError,
                    httpx2.HTTPStatusError, MCPError) as error:
                if isinstance(error, MCPError) and error.code not in (
                    REQUEST_TIMEOUT, CONNECTION_CLOSED,
                ):
                    raise
                if isinstance(error, httpx2.HTTPStatusError) and (
                    error.response.status_code in {401, 403}
                ):
                    raise TeamPlayerError("TEAMPLAYER_PERMISSION_DENIED", operation=name) from None
                if isinstance(error, httpx2.HTTPStatusError) and (
                    error.response.status_code not in {408, 429, 502, 503, 504}
                ):
                    raise
                if writing:
                    raise TeamPlayerError("TEAMPLAYER_WRITE_OUTCOME_UNKNOWN",
                                          operation=name) from None
                if attempt == len(delays):
                    raise TeamPlayerError("TEAMPLAYER_READ_BUDGET_EXHAUSTED",
                                          operation=name, attempts=attempt + 1) from None
            await asyncio.sleep(delays[attempt])

    async def verify_catalog(self):
        names, seen, cursor = set(), set(), None
        catalog = {}
        try:
            for _ in range(100):
                page = await self._request("list_tools", lambda cursor=cursor: (
                    self._client.list_tools(cursor=cursor, cache_mode="bypass")
                ))
                for tool in page.tools:
                    if tool.name in names:
                        raise TeamPlayerError("TEAMPLAYER_CATALOG_DUPLICATE")
                    names.add(tool.name)
                    catalog[tool.name] = tool
                    if tool.name in READ_TOOLS:
                        if not tool.annotations or tool.annotations.read_only_hint is not True:
                            raise TeamPlayerError("TEAMPLAYER_READ_CAPABILITY_CHANGED")
                        schema = tool.input_schema
                        if tool.name in {"get_me", "list_projects"}:
                            required = set()
                        else:
                            required = {"projectId"} | (
                                {"taskId"} if tool.name == "get_task" else set()
                            )
                        if (
                            schema.get("type") != "object"
                            or set(schema.get("required", [])) != required
                        ):
                            raise TeamPlayerError("TEAMPLAYER_CATALOG_CHANGED")
                        # A new cursor/page contract must be implemented explicitly, not ignored.
                        if tool.name in {"list_epics", "list_tasks"} and any(
                            k in schema.get("properties", {})
                            for k in ("cursor", "page", "pageSize", "limit")
                        ):
                            raise TeamPlayerError("TEAMPLAYER_PAGINATION_UNSUPPORTED")
                cursor = page.next_cursor
                if cursor is None:
                    break
                if cursor in seen:
                    raise TeamPlayerError("TEAMPLAYER_CATALOG_CURSOR_LOOP")
                seen.add(cursor)
            else:
                raise TeamPlayerError("TEAMPLAYER_CATALOG_PAGE_LIMIT")
            if not READ_TOOLS <= names:
                raise TeamPlayerError("TEAMPLAYER_READ_TOOLS_MISSING")
            flags = catalog["list_epics"].input_schema.get("properties", {})
            if "includeArchived" in flags and flags["includeArchived"].get("type") != "boolean":
                raise TeamPlayerError("TEAMPLAYER_ARCHIVE_CONTRACT_CHANGED")
            self.archive_contract = "includeArchived" in flags
            self._catalog = catalog
        except TeamPlayerError:
            raise
        except Exception:
            raise TeamPlayerError("TEAMPLAYER_CATALOG_UNAVAILABLE") from None

    async def read(self, name, arguments):
        if name not in READ_TOOLS:
            raise TeamPlayerError("TEAMPLAYER_READ_OPERATION_DENIED")
        return await self._invoke(name, arguments)

    async def _invoke(self, name, arguments, *, writing=False):
        if writing:
            check_ownership()
        try:
            result = await self._request(
                name, lambda: self._client.call_tool(name, arguments), writing=writing
            )
            texts = [block.text for block in result.content if block.type == "text"]
            if len(texts) != 1:
                raise TeamPlayerError("TEAMPLAYER_RESPONSE_INVALID")
            if len(texts[0].encode()) > MAX_RESPONSE_BYTES:
                raise TeamPlayerError("TEAMPLAYER_RESPONSE_TOO_LARGE")

            def unique(pairs):
                result = {}
                for key, value in pairs:
                    if key in result:
                        raise ValueError
                    result[key] = value
                return result

            payload = json.loads(texts[0], object_pairs_hook=unique)
            if result.is_error or payload.get("success") is not True:
                error = payload.get("error") or {}
                code = error.get("errorCode", payload.get("code"))
                safe = {
                    "task_not_found": "TEAMPLAYER_TASK_NOT_FOUND",
                    "permission_denied": "TEAMPLAYER_PERMISSION_DENIED",
                    "version_conflict": "TEAMPLAYER_VERSION_CONFLICT",
                    "approval_required": "TEAMPLAYER_APPROVAL_REQUIRED",
                    "approval_rejected": "TEAMPLAYER_APPROVAL_REJECTED",
                }
                raise TeamPlayerError(
                    safe.get(
                        code, "TEAMPLAYER_WRITE_REJECTED" if writing else "TEAMPLAYER_READ_REJECTED"
                    ),
                    current_version=payload.get("currentVersion"), operation=name,
                )
            return payload["data"]
        except TeamPlayerError:
            raise
        except Exception:
            code = ("TEAMPLAYER_WRITE_OUTCOME_UNKNOWN" if writing
                    else "TEAMPLAYER_RESPONSE_UNAVAILABLE")
            raise TeamPlayerError(code, operation=name) from None


class TeamPlayerMCPWriter(TeamPlayerMCPAdapter):
    """Operator transport; services independently authorize Actor, state and proof."""

    WRITE_TOOLS = frozenset({"update_task_status", "update_task_details", "update_epic_status"})

    def verify_write_catalog(self):
        for name in self.WRITE_TOOLS:
            tool = getattr(self, "_catalog", {}).get(name)
            if tool is None or not tool.annotations or tool.annotations.read_only_hint is not False:
                raise TeamPlayerError("TEAMPLAYER_WRITE_TOOLS_UNVERIFIED")
            schema = tool.input_schema
            required = (
                {"projectId", "epicId", "version", "status"}
                if name == "update_epic_status"
                else {"request"}
            )
            if set(schema.get("required", [])) != required:
                raise TeamPlayerError("TEAMPLAYER_WRITE_SCHEMA_CHANGED")
            if name != "update_epic_status":
                request = schema.get("properties", {}).get("request", {})
                fields = {"projectId", "taskId", "version"} | (
                    {"status"} if name == "update_task_status" else {"changeReason"}
                )
                if request.get("type") != "object" or set(request.get("required", [])) != fields:
                    raise TeamPlayerError("TEAMPLAYER_WRITE_SCHEMA_CHANGED")

    async def write(self, name, arguments):
        if name not in self.WRITE_TOOLS:
            raise TeamPlayerError("TEAMPLAYER_WRITE_OPERATION_DENIED")
        self.verify_write_catalog()
        return await self._invoke(name, arguments, writing=True)

    async def create_plan_card(self, name, arguments):
        """Separate V2 capability. Do not extend the status writer's allowlist."""
        schemas = {
            "create_epic": {"projectId", "name", "description", "idempotencyKey"},
            "create_task": {"request", "idempotencyKey"},
        }
        if name not in schemas:
            raise TeamPlayerError("TEAMPLAYER_WRITE_OPERATION_DENIED")
        for operation, required in schemas.items():
            tool = getattr(self, "_catalog", {}).get(operation)
            if not tool or not tool.annotations or tool.annotations.read_only_hint is not False:
                raise TeamPlayerError("TEAMPLAYER_WRITE_TOOLS_UNVERIFIED")
            schema = tool.input_schema
            fields = schema.get("properties", {})
            if (set(schema.get("required", [])) != required
                    or fields.get("idempotencyKey", {}).get("type") != "string"):
                raise TeamPlayerError("TEAMPLAYER_WRITE_SCHEMA_CHANGED")
            if operation == "create_task":
                request = fields.get("request", {})
                if (set(request.get("required", [])) != {
                    "projectId", "name", "description", "taskType", "priority",
                    "acceptanceCriteria", "executionOwnerKind", "validationOwnerKind",
                } or not {"responsibleUserId", "validationUserId", "epicId", "dependsOnTaskIds"}
                        <= request.get("properties", {}).keys()):
                    raise TeamPlayerError("TEAMPLAYER_WRITE_SCHEMA_CHANGED")
        return await self._invoke(name, arguments, writing=True)
