# Build Your Own Ride-Hailing System

> **Engineering Behind Ride-Hailing & Mapping Systems** — 9-Week Roadmap (Weeks 1–4)

This repository contains my completed deliverables for the first 4 weeks of the ride-hailing system engineering roadmap. Each week focuses on a different layer of the system — from high-level architecture design to low-level algorithm implementation.

---

## 📂 Repository Structure

```
├── week1/          System Design Foundations & The Big Picture
│   ├── diagrams/
│   │   ├── architecture.png     ✅ Architecture diagram (all 9 components)
│   │   ├── architecture.svg     ✅ SVG version
│   │   └── REFLECTION.md        ✅ Completed reflection
│   ├── resources/               Provided cheat sheets (CAP theorem, etc.)
│   └── starter/                 Excalidraw template
│
├── week2/          Graphs & Dijkstra's Algorithm
│   ├── deliverable/
│   │   ├── dijkstra.py          ✅ Dijkstra from scratch (heapq) — PASS ✅
│   │   └── REFLECTION.md        ✅ Completed reflection
│   ├── resources/               Graph representations, walkthrough
│   └── starter/
│       └── graph.py             10-node weighted graph
│
├── week3/          A*, Heuristics & Real Road Networks
│   ├── deliverable/
│   │   ├── astar.py             ✅ A* with Haversine heuristic on OSMnx
│   │   └── REFLECTION.md        ✅ Completed reflection
│   ├── resources/               A* vs Dijkstra, Haversine explainer
│   └── starter/
│       ├── points.py            Lat/lng route pairs
│       └── osmnx_quickstart.py  OSMnx minimal example
│
├── week4/          Geospatial Indexing: Geohashing, Quadtrees & H3
│   ├── deliverable/
│   │   ├── nearby_drivers.py    ✅ Geohash-based nearby search (2.4ms avg)
│   │   └── REFLECTION.md        ✅ Completed reflection
│   ├── resources/               Geohash explainer, H3 comparison
│   └── starter/
│       └── seed_drivers.py      Driver seeding script
```

---

## ✅ Deliverable Status

| Week | Topic | Deliverable | Status |
|------|-------|------------|--------|
| 1 | System Design Foundations | Architecture diagram (9 components, annotated arrows) | ✅ Complete |
| 2 | Graphs & Dijkstra | Dijkstra from scratch with heapq | ✅ PASS |
| 3 | A* & Real Roads | A* + Dijkstra comparison on OSMnx road network | ✅ Complete |
| 4 | Geospatial Indexing | Nearby drivers service (<50ms target) | ✅ 2.4ms avg |

---

## 🛠️ How to Run

### Week 2 — Dijkstra
```bash
cd week2/deliverable
python dijkstra.py
```

### Week 3 — A* (requires `pip install osmnx matplotlib folium`)
```bash
cd week3/deliverable
python astar.py
```

### Week 4 — Nearby Drivers (pure Python, no dependencies)
```bash
cd week4/deliverable
python nearby_drivers.py
```

---

## 📊 Key Results

### Week 2: Dijkstra Verification
```
Source: Node 0
Node 0 → distance:   0    path: [0]
Node 1 → distance:   4    path: [0, 1]
Node 2 → distance:  12    path: [0, 1, 2]
...
Verification: PASS ✅
```

### Week 4: Nearby Drivers Benchmark
```
Seeding 10,000 fake drivers across Hyderabad...
Rider location: (17.385, 78.4867)
1. driver_06855  →  0.11 km
2. driver_07770  →  0.31 km
3. driver_09802  →  0.34 km
4. driver_09100  →  0.60 km
5. driver_01786  →  0.63 km
Query time: 2.4 ms  ✅ (target: under 50ms)
```
