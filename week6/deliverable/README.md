# Week 6 Verification

Run two server instances when Redis is available:

```bash
uvicorn server:app --port 8000
uvicorn server:app --port 8001
python ../starter/driver_simulator.py --server ws://localhost:8000 --trip abc123 --driver driver_001
```

Expected flow:

```text
Driver connected to trip abc123
Published location to Redis channel trip:abc123: {...}
Rider connected to trip abc123
Subscribed to Redis channel trip:abc123
```

If Redis is not running, the server falls back to local in-process delivery so the WebSocket endpoints can still be tested during development.