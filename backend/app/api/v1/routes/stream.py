import asyncio
import json

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse

from app.core.security import get_current_user_sse
from app.models.user import User
from app.services.stream_service import stream_service

router = APIRouter(prefix="/stream", tags=["Real-Time Monitoring"])


@router.get("/events")
async def stream_events(
    request: Request,
    current_user: User = Depends(get_current_user_sse),
):
    """Server-Sent Events stream delivering real-time transactions, alerts, and investigation updates."""
    queue = stream_service.subscribe()

    async def event_generator():
        try:
            connected_payload = json.dumps(
                {"event": "connected", "data": {"user": current_user.email, "role": current_user.role.name}}
            )
            yield f"data: {connected_payload}\n\n"

            while True:
                if await request.is_disconnected():
                    break
                try:
                    msg = await asyncio.wait_for(queue.get(), timeout=15.0)
                    yield f"data: {msg}\n\n"
                except asyncio.TimeoutError:
                    yield ": keepalive\n\n"
        finally:
            stream_service.unsubscribe(queue)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
