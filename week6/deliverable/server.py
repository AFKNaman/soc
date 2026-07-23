"""Week 6 WebSocket location streaming server."""

import asyncio
import json
import os
from collections import defaultdict
from datetime import datetime

import redis.asyncio as aioredis
from fastapi import FastAPI, WebSocket, WebSocketDisconnect

app = FastAPI(title="Week 6 Real-Time Location Streaming")
REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379")

LOCAL_CHANNELS: dict[str, list[dict]] = defaultdict(list)


class ConnectionManager:
    def __init__(self):
        self.active_riders: dict[str, list[WebSocket]] = defaultdict(list)
        self.subscription_tasks: dict[str, asyncio.Task] = {}

    async def connect_rider(self, trip_id: str, websocket: WebSocket):
        await websocket.accept()
        self.active_riders[trip_id].append(websocket)
        if trip_id not in self.subscription_tasks or self.subscription_tasks[trip_id].done():
            self.subscription_tasks[trip_id] = asyncio.create_task(subscribe_to_trip(trip_id))

    def disconnect_rider(self, trip_id: str, websocket: WebSocket):
        riders = self.active_riders.get(trip_id, [])
        if websocket in riders:
            riders.remove(websocket)
        if not riders:
            self.active_riders.pop(trip_id, None)
            task = self.subscription_tasks.pop(trip_id, None)
            if task:
                task.cancel()

    async def broadcast_to_riders(self, trip_id: str, message: dict):
        stale = []
        for websocket in list(self.active_riders.get(trip_id, [])):
            try:
                await websocket.send_json(message)
            except WebSocketDisconnect:
                stale.append(websocket)
            except RuntimeError:
                stale.append(websocket)
        for websocket in stale:
            self.disconnect_rider(trip_id, websocket)


manager = ConnectionManager()


async def get_redis():
    client = aioredis.from_url(REDIS_URL, decode_responses=True)
    await client.ping()
    return client


async def publish_location(trip_id: str, payload: dict):
    payload.setdefault("timestamp", datetime.utcnow().isoformat())
    channel = f"trip:{trip_id}"
    try:
        r = await get_redis()
        await r.publish(channel, json.dumps(payload))
        await r.aclose()
        print(f"Published location to Redis channel {channel}: {payload}")
    except Exception:
        LOCAL_CHANNELS[channel].append(payload)
        await manager.broadcast_to_riders(trip_id, payload)
        print(f"Redis unavailable; delivered locally on {channel}: {payload}")


async def subscribe_to_trip(trip_id: str):
    channel = f"trip:{trip_id}"
    try:
        r = await get_redis()
        pubsub = r.pubsub()
        await pubsub.subscribe(channel)
        print(f"Subscribed to Redis channel {channel}")
        async for message in pubsub.listen():
            if message.get("type") == "message":
                data = json.loads(message["data"])
                await manager.broadcast_to_riders(trip_id, data)
    except asyncio.CancelledError:
        raise
    except Exception:
        while trip_id in manager.active_riders:
            while LOCAL_CHANNELS[channel]:
                await manager.broadcast_to_riders(trip_id, LOCAL_CHANNELS[channel].pop(0))
            await asyncio.sleep(0.5)


@app.websocket("/ws/driver/{trip_id}")
async def driver_websocket(websocket: WebSocket, trip_id: str):
    await websocket.accept()
    print(f"Driver connected to trip {trip_id}")
    try:
        while True:
            data = await websocket.receive_json()
            data["trip_id"] = trip_id
            await publish_location(trip_id, data)
            await websocket.send_json({"type": "ack", "status": "received"})
    except WebSocketDisconnect:
        print(f"Driver disconnected from trip {trip_id}")


@app.websocket("/ws/rider/{trip_id}")
async def rider_websocket(websocket: WebSocket, trip_id: str):
    await manager.connect_rider(trip_id, websocket)
    print(f"Rider connected to trip {trip_id}")
    try:
        while True:
            message = await websocket.receive_text()
            if message == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        manager.disconnect_rider(trip_id, websocket)
        print(f"Rider disconnected from trip {trip_id}")


@app.get("/health")
async def health():
    return {"status": "ok", "active_trips": list(manager.active_riders.keys())}
