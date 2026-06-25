# Build Your Own Ride-Hailing System

This repository contains the Week 1 to Week 4 deliverables for the ride-hailing system roadmap.

## Structure

```text
week1/
  diagrams/
    architecture.png
    REFLECTION.md
  resources/
  starter/

week2/
  deliverable/
    dijkstra.py
    REFLECTION.md
  resources/
  starter/

week3/
  deliverable/
    astar.py
    REFLECTION.md
  resources/
  starter/

week4/
  deliverable/
    nearby_drivers.py
    REFLECTION.md
  resources/
  starter/
```

## Run

Week 2:

```bash
python week2/deliverable/dijkstra.py
```

Week 3:

```bash
pip install osmnx matplotlib folium
python week3/deliverable/astar.py
```

Week 4:

```bash
python week4/deliverable/nearby_drivers.py
```

Week 4 uses an in-memory geohash index and benchmarks the query over 100 runs.
