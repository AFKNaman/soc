"""Week 7 matching and dispatch service."""

import asyncio
import json
import os
import sys
import time
import uuid
from pathlib import Path

import redis.asyncio as aioredis

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "starter"))
from state_machine import DriverStatus, TripStatus, WSMessageType

REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379")
LOCK_TTL_MS = 20_000
ACCEPT_TIMEOUT_S = float(os.environ.get("ACCEPT_TIMEOUT_S", "15"))
MAX_REMATCH_ATTEMPTS = 3
AUTO_ACCEPT_SMOKE_TEST = os.environ.get("AUTO_ACCEPT_SMOKE_TEST", "1") == "1"

TRIP_STATE: dict[str, dict] = {}
DRIVER_STATE: dict[str, str] = {}


class LocalRedis:
    locks: dict[str, tuple[str, float]] = {}
    values: dict[str, tuple[str, float | None]] = {}
    published: list[tuple[str, str]] = []

    async def set(self, key: str, value: str, nx: bool = False, px: int | None = None):
        self._expire_old(key)
        if nx and key in self.locks:
            return None
        expires_at = time.time() + px / 1000 if px else None
        if key.startswith("driver:lock:"):
            self.locks[key] = (value, expires_at or float("inf"))
        else:
            self.values[key] = (value, expires_at)
        return True

    async def get(self, key: str):
        self._expire_old(key)
        if key in self.locks:
            return self.locks[key][0]
        if key in self.values:
            return self.values[key][0]
        return None

    async def delete(self, key: str):
        self.locks.pop(key, None)
        self.values.pop(key, None)
        return 1

    async def eval(self, script: str, numkeys: int, key: str, token: str):
        if await self.get(key) == token:
            await self.delete(key)
            return 1
        return 0

    async def publish(self, channel: str, message: str):
        self.published.append((channel, message))
        print(f"[PubSub] {channel}: {message}")
        return 1

    async def aclose(self):
        return None

    def _expire_old(self, key: str):
        now = time.time()
        if key in self.locks and self.locks[key][1] <= now:
            self.locks.pop(key, None)
        if key in self.values:
            _, expires_at = self.values[key]
            if expires_at is not None and expires_at <= now:
                self.values.pop(key, None)


async def get_redis_client():
    try:
        client = aioredis.from_url(REDIS_URL, decode_responses=True)
        await client.ping()
        return client
    except Exception:
        return LocalRedis()


async def acquire_driver_lock(r, driver_id: str) -> str | None:
    token = str(uuid.uuid4())
    key = f"driver:lock:{driver_id}"
    result = await r.set(key, token, nx=True, px=LOCK_TTL_MS)
    return token if result else None


async def release_driver_lock(r, driver_id: str, token: str) -> bool:
    lua_script = """
    if redis.call('get', KEYS[1]) == ARGV[1] then
        return redis.call('del', KEYS[1])
    else
        return 0
    end
    """
    key = f"driver:lock:{driver_id}"
    result = await r.eval(lua_script, 1, key, token)
    return bool(result)


async def notify_driver(r, driver_id: str, trip_id: str, payload: dict):
    message = json.dumps({"type": WSMessageType.RIDE_REQUEST, "trip_id": trip_id, **payload})
    await r.publish(f"driver:{driver_id}", message)


async def notify_rider(r, trip_id: str, message: dict):
    await r.publish(f"trip:{trip_id}", json.dumps(message))


async def wait_for_driver_accept(r, trip_id: str, driver_id: str) -> bool:
    if AUTO_ACCEPT_SMOKE_TEST and isinstance(r, LocalRedis):
        await asyncio.sleep(0.2)
        return True

    key = f"accept:{trip_id}:{driver_id}"
    deadline = time.monotonic() + ACCEPT_TIMEOUT_S
    while time.monotonic() < deadline:
        if await r.get(key):
            await r.delete(key)
            return True
        await asyncio.sleep(0.5)
    return False


async def get_nearby_online_drivers(pickup_lat: float, pickup_lng: float, limit: int = 5) -> list[dict]:
    return [
        {"driver_id": "driver_042", "lat": pickup_lat + 0.001, "lng": pickup_lng + 0.001, "distance_km": 0.21},
        {"driver_id": "driver_019", "lat": pickup_lat + 0.002, "lng": pickup_lng - 0.001, "distance_km": 0.34},
        {"driver_id": "driver_088", "lat": pickup_lat - 0.002, "lng": pickup_lng + 0.002, "distance_km": 0.45},
    ][:limit]


async def update_trip_status(trip_id: str, new_status: str, driver_id: str | None = None):
    record = TRIP_STATE.setdefault(trip_id, {"history": []})
    record["status"] = new_status
    if driver_id:
        record["driver_id"] = driver_id
    record["history"].append({"status": new_status, "driver_id": driver_id, "timestamp": time.time()})
    print(f"[DB] Trip {trip_id} -> {new_status}" + (f" (driver: {driver_id})" if driver_id else ""))


async def update_driver_status(driver_id: str, new_status: str):
    DRIVER_STATE[driver_id] = new_status
    print(f"[DB] Driver {driver_id} -> {new_status}")


async def dispatch_trip(trip_id: str, pickup_lat: float, pickup_lng: float) -> dict:
    r = await get_redis_client()
    print(f"\n[Dispatch] Trip {trip_id} - starting dispatch")
    await update_trip_status(trip_id, TripStatus.MATCHING)

    drivers = await get_nearby_online_drivers(pickup_lat, pickup_lng, limit=10)
    if not drivers:
        await update_trip_status(trip_id, TripStatus.CANCELLED)
        return {"success": False, "reason": "no_drivers_available", "status": TripStatus.CANCELLED}

    for attempt, driver in enumerate(drivers[:MAX_REMATCH_ATTEMPTS], start=1):
        driver_id = driver["driver_id"]
        print(f"\n[Dispatch] Attempt {attempt}/{MAX_REMATCH_ATTEMPTS} - trying driver {driver_id}")
        lock_token = await acquire_driver_lock(r, driver_id)
        if not lock_token:
            print(f"[Dispatch] Driver {driver_id} is locked; trying next driver")
            continue

        try:
            await update_driver_status(driver_id, DriverStatus.PENDING_ACCEPT)
            await update_trip_status(trip_id, TripStatus.PENDING_ACCEPT, driver_id)
            await notify_driver(r, driver_id, trip_id, {"pickup_lat": pickup_lat, "pickup_lng": pickup_lng, "distance_km": driver["distance_km"]})

            accepted = await wait_for_driver_accept(r, trip_id, driver_id)
            if accepted:
                await update_trip_status(trip_id, TripStatus.ACCEPTED, driver_id)
                await update_driver_status(driver_id, DriverStatus.EN_ROUTE)
                await notify_rider(r, trip_id, {"type": WSMessageType.DRIVER_ASSIGNED, "trip_id": trip_id, "driver_id": driver_id, "eta_minutes": 4})
                await release_driver_lock(r, driver_id, lock_token)
                await r.aclose()
                return {"success": True, "driver_id": driver_id, "status": TripStatus.ACCEPTED}

            print(f"[Dispatch] Driver {driver_id} timed out; re-matching")
            await update_driver_status(driver_id, DriverStatus.ONLINE)
            await update_trip_status(trip_id, TripStatus.MATCHING)
        finally:
            await release_driver_lock(r, driver_id, lock_token)

    await update_trip_status(trip_id, TripStatus.CANCELLED)
    await notify_rider(r, trip_id, {"type": WSMessageType.NO_DRIVER_FOUND, "trip_id": trip_id, "message": "No drivers available. Please try again."})
    await r.aclose()
    return {"success": False, "reason": "no_driver_accepted", "status": TripStatus.CANCELLED}


if __name__ == "__main__":
    result = asyncio.run(dispatch_trip(str(uuid.uuid4()), 17.3850, 78.4867))
    print(f"\nDispatch result: {result}")
