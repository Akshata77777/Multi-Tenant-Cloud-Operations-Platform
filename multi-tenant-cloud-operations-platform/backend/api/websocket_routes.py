"""
WebSocket endpoint for real-time notification delivery to the frontend.
"""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from websocket.connection_manager import manager

router = APIRouter(tags=["WebSocket"])


@router.websocket("/ws/notifications")
async def websocket_notifications(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            # Keep connection alive; client doesn't need to send anything.
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
