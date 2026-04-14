"""
WebSocket Routes — Real-time engagement streaming.

WS /ws/engagement/{session_id}  → Teacher receives live alerts + per-student scores
WS /ws/student/{student_id}     → Student receives their live engagement feedback
"""

import asyncio
import json
import random
from datetime import datetime

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from loguru import logger

router = APIRouter()


class ConnectionManager:
    """Manages active WebSocket connections for broadcast."""

    def __init__(self):
        self.sessions: dict[str, list[WebSocket]] = {}  # session_id → [ws, ...]

    async def connect(self, session_id: str, ws: WebSocket):
        await ws.accept()
        self.sessions.setdefault(session_id, []).append(ws)
        logger.info(f"WS connected: session={session_id}, total={len(self.sessions[session_id])}")

    def disconnect(self, session_id: str, ws: WebSocket):
        if session_id in self.sessions:
            self.sessions[session_id].discard(ws)

    async def broadcast(self, session_id: str, data: dict):
        """Send a message to all subscribers of a session."""
        dead = []
        for ws in self.sessions.get(session_id, []):
            try:
                await ws.send_json(data)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.sessions[session_id].discard(ws)


manager = ConnectionManager()


@router.websocket("/engagement/{session_id}")
async def engagement_stream(ws: WebSocket, session_id: str):
    """
    Teacher dashboard WebSocket.
    Streams live per-student engagement scores every 5s (simulated in demo mode).
    In production: receives data from client frame-analysis POSTs and broadcasts here.
    """
    await manager.connect(session_id, ws)
    try:
        while True:
            # In production: listen for Redis pub/sub events from the engagement endpoint
            # Demo: generate simulated engagement data
            payload = {
                "type": "engagement_update",
                "session_id": session_id,
                "timestamp": datetime.now().isoformat(),
                "students": [
                    {
                        "student_id": f"stu_{i:03d}",
                        "name": f"Student {i}",
                        "engagement_score": round(random.gauss(65, 20), 1),
                        "attention": round(random.gauss(60, 25), 1),
                        "emotion": random.choice(["happy", "neutral", "focused"]),
                        "is_alert": random.random() < 0.1,
                    }
                    for i in range(1, 31)  # 30 students
                ],
            }
            # Clamp scores to [0, 100]
            for s in payload["students"]:
                s["engagement_score"] = max(0, min(100, s["engagement_score"]))
                s["attention"] = max(0, min(100, s["attention"]))

            await ws.send_json(payload)
            await asyncio.sleep(5)

    except WebSocketDisconnect:
        manager.disconnect(session_id, ws)
        logger.info(f"WS disconnected: session={session_id}")


@router.websocket("/student/{student_id}")
async def student_feedback_stream(ws: WebSocket, student_id: str):
    """
    Student-facing WebSocket.
    Sends real-time engagement feedback and alerts to the student.
    """
    await ws.accept()
    try:
        while True:
            score = round(max(0, min(100, random.gauss(68, 18))), 1)
            alert = score < 40

            await ws.send_json({
                "type": "personal_feedback",
                "engagement_score": score,
                "attention_level": "High" if score > 70 else "Medium" if score > 45 else "Low",
                "alert": alert,
                "message": "Great focus! Keep it up 🎯" if score > 70
                           else "Stay focused — your engagement is dropping ⚠️" if alert
                           else "You're doing well 📚",
                "timestamp": datetime.now().isoformat(),
            })
            await asyncio.sleep(5)

    except WebSocketDisconnect:
        logger.info(f"Student WS disconnected: {student_id}")
