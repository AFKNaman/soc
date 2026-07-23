# Build Your Own Ride-Hailing System

This repository contains the Week 1 to Week 7 deliverables for the ride-hailing system roadmap.

## Structure

```text
week1/  system design diagram and reflection
week2/  Dijkstra shortest-path implementation
week3/  A* routing with Haversine heuristic
week4/  nearby-driver geohash indexing
week5/  FastAPI REST API with JWT auth
week6/  WebSocket location streaming with Redis Pub/Sub
week7/  dispatch service with driver locks and rematching
```

## Run

Week 2:

```bash
python week2/deliverable/dijkstra.py
```

Week 4:

```bash
python week4/deliverable/nearby_drivers.py
```

Week 5:

```bash
pip install "fastapi[standard]" "python-jose[cryptography]" passlib
cd week5/deliverable
uvicorn main:app --reload
```

Week 6:

```bash
pip install "fastapi[standard]" redis websockets
cd week6/deliverable
uvicorn server:app --port 8000
```

Week 7:

```bash
python week7/deliverable/dispatch.py
```

PostgreSQL schema for Week 5 is in `week5/starter/schema.sql`.