"""A slow operator-supplied reviewer must not hold the scheduler lock indefinitely."""

import asyncio
import inspect
from contextvars import copy_context
from threading import BoundedSemaphore, Thread


class ReviewBusy(TimeoutError):
    """No request was sent because the previous blocking callback is still running."""


class ReviewTransport:
    def __init__(self):
        # At most one unfinished synchronous callback per scheduler, even after timeout.
        self._available = BoundedSemaphore(1)

    async def request(self, provider, context, *, timeout):
        async with asyncio.timeout(timeout) as deadline:
            if inspect.iscoroutinefunction(provider):
                result = await provider(context)
            else:
                result = await self._invoke_sync(provider, context)
                if inspect.isawaitable(result):
                    result = await result
            if deadline.expired() or asyncio.get_running_loop().time() >= deadline.when():
                raise TimeoutError
            return result

    async def _invoke_sync(self, provider, context):
        if not self._available.acquire(blocking=False):
            raise ReviewBusy
        loop = asyncio.get_running_loop()
        reply = loop.create_future()

        def deliver(value, failed):
            if reply.done():
                if inspect.iscoroutine(value):
                    value.close()
            elif failed:
                reply.set_exception(RuntimeError("review provider unavailable"))
            else:
                reply.set_result(value)

        def invoke():
            try:
                value, failed = provider(context), False
            except BaseException:
                value, failed = None, True
            finally:
                self._available.release()
            try:
                loop.call_soon_threadsafe(deliver, value, failed)
            except RuntimeError:  # The requesting loop has already closed.
                if inspect.iscoroutine(value):
                    value.close()

        thread = Thread(target=copy_context().run, args=(invoke,), daemon=True)
        try:
            thread.start()
        except BaseException:
            self._available.release()
            raise
        return await reply
