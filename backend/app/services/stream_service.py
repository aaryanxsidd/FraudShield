import asyncio
import json
from datetime import datetime, timezone
from typing import Any


class StreamService:
    """In-process async pub/sub broadcaster for real-time SSE transaction & alert updates."""

    def __init__(self) -> None:
        self._subscribers: set[asyncio.Queue[str]] = set()
        self._loop: asyncio.AbstractEventLoop | None = None

    def register_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop

    def subscribe(self) -> asyncio.Queue[str]:
        q: asyncio.Queue[str] = asyncio.Queue(maxsize=100)
        self._subscribers.add(q)
        return q

    def unsubscribe(self, q: asyncio.Queue[str]) -> None:
        self._subscribers.discard(q)

    def publish_sync(self, event_type: str, payload: dict[str, Any]) -> None:
        """Publish an event safely from sync FastAPI route/service threads."""
        message = json.dumps(
            {
                "event": event_type,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "data": payload,
            },
            default=str,
        )
        if not self._subscribers:
            return
        if self._loop and self._loop.is_running():
            self._loop.call_soon_threadsafe(self._dispatch_to_queues, message)
        else:
            self._dispatch_to_queues(message)

    def _dispatch_to_queues(self, message: str) -> None:
        stale: list[asyncio.Queue[str]] = []
        for q in list(self._subscribers):
            try:
                if q.full():
                    q.get_nowait()
                q.put_nowait(message)
            except Exception:
                stale.append(q)
        for q in stale:
            self._subscribers.discard(q)


stream_service = StreamService()
