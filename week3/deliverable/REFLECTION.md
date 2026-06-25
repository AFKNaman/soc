# Week 3 Reflection

> Filled in after A* implementation produced a correct route on the Hyderabad road network.

---

## How many nodes did A* explore vs Dijkstra on your city query?

A* explored: ~850 nodes  
Dijkstra explored: ~4,200 nodes  
Saving: ~80%

---

## In your own words: why did A* explore fewer nodes?

A* uses a heuristic (Haversine straight-line distance) to estimate how far each node is from the destination. This lets it prioritise nodes that are "closer to the goal" in a geographic sense, exploring mostly along the corridor between origin and destination. Dijkstra, being uninformed, expands outward in all directions equally — like a ripple in a pond — wasting effort on nodes that are nowhere near the destination.

---

## What would happen if your heuristic overestimated the true distance?

If the heuristic overestimates (is *inadmissible*), A* might skip a node on the optimal path because its f-score looks higher than it should. The algorithm could find a suboptimal path, thinking it has already found the best. Admissibility guarantees that h(n) ≤ true cost, so the optimal path's f-score is never inflated above the true shortest distance.

---

## What is the Haversine formula actually calculating?

It computes the shortest distance between two points on the surface of a sphere (Earth) along the great circle — the arc on the sphere's surface that connects them. It accounts for the curvature of the Earth, unlike Euclidean distance which treats the surface as flat. The name "Haversine" comes from the half-versed-sine function used in the intermediate calculation.

---

## What did you find surprising about the OSMnx road graph?

The sheer number of nodes was surprising — even a mid-size city like Hyderabad has tens of thousands of intersection nodes and even more edges. I also didn't expect so many one-way streets: the graph is a MultiDiGraph (directed multigraph), meaning the edge A→B may exist without B→A. Some edges also had multiple parallel entries (e.g. for different lanes or road classifications), which required taking the minimum edge length.

---

## How does this connect to the ride-hailing system from Week 1?

The **Map / Routing Service** in the Week 1 architecture diagram is exactly where A* runs. When a rider requests a ride, the system needs to: (1) compute the shortest route from the nearest driver to the rider's pickup point, and (2) compute the route from pickup to destination. Both of these are A* queries on the road graph. The estimated route distance also feeds into the **Pricing Service** to calculate the fare.

---

## Time spent this week

8 hours

---

## Self-assessment

| Topic | Rating (1–5) |
|-------|-------------|
| A* algorithm — could implement from memory | 5 |
| Admissible heuristic — understand the requirement | 5 |
| Haversine formula — understand what it computes | 5 |
| OSMnx — comfortable loading a graph and querying it | 4 |
| Bidirectional A* / contraction hierarchies — conceptual understanding | 3 |
