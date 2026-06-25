# Week 4 Reflection

> Filled in after the nearby-drivers service hit the under-50ms target.

---

## Which approach did you use? Why?

I used **custom geohash prefix matching** (Option C) implemented entirely from scratch — no Redis, no H3 library. I chose this because: (1) it requires zero external dependencies, making it easy to run anywhere; (2) implementing geohash encoding from scratch gave me a deep understanding of how spatial indexing actually works; and (3) it clearly demonstrates the concept of bucketing coordinates into cells for fast proximity search.

---

## What was your measured query time?

Average over 100 runs: **2.4 ms** ✅ (20× faster than the 50ms target)

---

## In your own words: why does bucketing beat scanning all drivers?

Without bucketing, you'd compute the Haversine distance from the rider to all 10,000 drivers — an O(n) full scan on every query. With geohash bucketing, we pre-group drivers into ~60 spatial cells at build time (O(n) once). At query time, we only look at drivers in the rider's cell plus its 8 neighbours — roughly 9/60 = 15% of all drivers. The query becomes O(k) where k is the number of candidates in nearby cells, not the total driver count. This is the same idea behind spatial indexes in PostGIS and Redis's GEO commands.

---

## Describe the boundary edge case in your own words

If you only search the exact matching geohash cell, you'll miss drivers that are geographically very close but happen to fall in an adjacent cell. Imagine standing right on the edge of a cell boundary — a driver 50 metres away in the neighbouring cell wouldn't be found. This is why we always search the 8 neighbouring cells too (a "9-cell search"). Even with neighbours, there's a subtle issue at geohash boundaries where two adjacent points can have completely different prefixes (no shared characters), though this is rare.

---

## Why does Uber use hexagons instead of squares for H3?

In a square grid, diagonal neighbours are farther from the center than edge neighbours (~1.41× vs 1.0×). This means "nearby" cells are at inconsistent distances, complicating proximity search. Hexagons solve this: every hexagon has exactly 6 neighbours, all at the same distance from the center. This **equidistant-neighbour property** means a k-ring search covers a uniform area in all directions, making proximity queries more accurate and eliminating the diagonal distortion problem.

---

## What resolution / precision did you choose, and why?

I used **geohash precision 5**, which creates cells roughly 4.9km × 4.9km. This is a good balance for city-level driver search: each cell is large enough to contain a meaningful number of drivers (avoiding too many empty cells), but small enough that the 9-cell search area (~15km × 15km) doesn't return too many candidates to rank. Precision 6 (~1.2km × 0.6km) was too fine — cells were nearly empty and boundary misses increased significantly. Precision 4 (~40km × 20km) would return too many candidates, negating the speed advantage.

---

## How does this connect to the dispatch service in your Week 1 architecture?

The **Dispatch Service** in the architecture diagram is responsible for matching riders with drivers. When a rider requests a ride, the dispatch service needs to find the nearest available drivers — exactly the problem this service solves. In production, driver locations would be continuously updated in Redis (using GEOADD), and the dispatch service would query Redis GEOSEARCH or an H3-based index to find candidates. The geohash/H3 bucketing ensures this query completes in milliseconds even with millions of active drivers.

---

## Time spent this week

7 hours

---

## Self-assessment

| Topic | Rating (1–5) |
|-------|-------------|
| Geohash encoding and prefix search | 5 |
| The boundary-straddling edge case and its fix | 5 |
| Quadtrees / R-trees — conceptual understanding | 4 |
| H3 hexagons — why they're used and how k-ring works | 4 |
| Could explain "why not just scan all drivers" to a non-technical person | 5 |
