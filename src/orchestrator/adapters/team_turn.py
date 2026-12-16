"""Bound each app-server tool request to the actual issuing turn."""

import time
from uuid import UUID

from orchestrator.adapters.team_agent import require


def tool(name, description, *fields):
    return dict(type="function", name=name, description=description, inputSchema=dict(
        type="object", required=list(fields), additionalProperties=False,
        properties={k: {"type": "string"} for k in fields},
    ))


COORDINATOR = [
    tool("select_task", "Select the exact authorized pilot task UUID and idle Worker-N.",
         "task", "worker"),
]
WORKER = [
    tool("working", "Acknowledge this assignment with the exact correlation.", "correlation"),
    tool("read_file", "Read one assigned file.", "path"),
    tool("write_file", "Replace one assigned UTF-8 file.", "path", "content"),
    tool("verify_work", "Run the project's registered tests."),
    tool("request_commit", "Commit verified work. Use the same key on retry.", "key"),
]


def run_turn(member, instruction, bind, invoke, *, seconds=240):
    channel, record, _ = member
    session = record["session"]
    deadline = time.monotonic() + seconds
    response = channel.call("turn/start", {
        "threadId": session, "input": [{"type": "text", "text": instruction}],
    })
    turn = str(UUID(response["turn"]["id"]))
    bind(turn)
    try:
        while True:
            left = deadline - time.monotonic()
            require(left > 0, "TURN_TIMEOUT")
            channel.socket.settimeout(left)
            message = channel.receive()
            body = message.get("params", {})
            if "id" in message:
                require(message.get("method") == "item/tool/call"
                        and body["threadId"] == session and body["turnId"] == turn
                        and isinstance(body["arguments"], dict), "UNBOUND_TOOL_REQUEST")
                result = invoke(turn, body["tool"], body["arguments"])
                channel.send({"id": message["id"], "result": {
                    "success": "error" not in result, "structuredContent": result,
                }})
            elif message.get("method") == "turn/completed":
                require(body["threadId"] == session and body["turn"]["id"] == turn
                        and body["turn"]["status"] == "completed", "TURN_INCOMPLETE")
                return turn
    finally:
        channel.socket.settimeout(15)
