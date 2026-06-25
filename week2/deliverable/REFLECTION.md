# Week 2 Reflection

> Filled in after Dijkstra implementation passed verification.

---

## Did your implementation pass verification on the first try?

Yes. The implementation passed on the first try against all 9 expected distances. The key was carefully following the standard Dijkstra pattern: initialise distances to infinity, use a min-heap seeded with the source at distance 0, and only process each node once via a visited set.

---

## What was the hardest part to implement?

Path reconstruction was the trickiest part. Rather than storing entire paths in the heap (which would be memory-expensive), I used a `previous` dictionary that maps each node to the node that preceded it on the shortest path. Reconstructing requires walking backward from the target to the source through this chain and then reversing the list — simple in hindsight but easy to get the edge cases wrong (e.g. the source node has `previous[source] = None`).

---

## In your own words: why does Dijkstra need a min-heap?

Without a min-heap, you'd have to scan all unvisited nodes to find the one with the smallest tentative distance — that's O(V) per iteration, giving O(V²) overall. The min-heap lets you extract the minimum in O(log V), and each edge relaxation is also O(log V) for the push. This drops the total complexity to O((V + E) log V), which is dramatically faster on sparse graphs like road networks where E ≈ 3V.

---

## Why would Dijkstra give wrong answers on a graph with negative edge weights?

Dijkstra assumes that once a node is "finalised" (popped from the heap), no shorter path to it can exist. With negative edges, a longer partial path could later become shorter after traversing a negative-weight edge. For example, if node A has distance 5 and is finalised, but a path through node B (distance 7) followed by a -4 edge to A would give distance 3 — Dijkstra would never discover this because A is already in the visited set.

---

## How does this connect to ride-hailing?

Dijkstra (or its informed variant A*) would run inside the **Map / Routing Service** from the Week 1 architecture. When a rider requests a trip, the system needs to compute the shortest driving route from the driver's current location to the rider's pickup point, and from there to the destination. This is exactly the single-source shortest path problem Dijkstra solves.

---

## Time spent this week

6 hours

---

## Self-assessment

| Topic | Rating (1–5) |
|-------|-------------|
| Adjacency list vs matrix — know when to use each | 5 |
| BFS and DFS — could implement from memory | 4 |
| Dijkstra — could implement from memory | 5 |
| Min-heap / heapq — understand how it works | 5 |
| Time complexity O((V+E) log V) — understand the derivation | 4 |
