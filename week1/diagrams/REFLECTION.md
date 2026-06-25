# Week 1 Reflection

> Filled in after completing the architecture diagram.

---

## What surprised me most about the architecture

I was surprised by how many different roles Redis plays in this system — it's not just a cache. It serves as a geospatial index (using GEOADD/GEOSEARCH for driver locations), a Pub/Sub messaging layer (for pushing ride offers to drivers in real-time), and a traditional cache (for hot data like pricing rules). A single Redis instance effectively replaces what would otherwise be three separate infrastructure components.

---

## The hardest trade-off I had to think through

The choice between monolith and microservices for a first version was the hardest decision. A monolith is simpler to deploy, debug, and reason about — and for a small team building an MVP, the operational overhead of microservices (service discovery, inter-service communication, distributed tracing) is significant. However, the ride-hailing domain has naturally distinct bounded contexts (dispatch, pricing, routing, trip management) with very different scaling profiles — the map/routing service is CPU-heavy while dispatch is I/O-heavy. I decided to go with microservices because these services need to scale independently, and the domain boundaries are clean enough that the complexity is justified from the start.

---

## One question I still have

How does the system handle the "thundering herd" problem when multiple drivers receive the same ride offer simultaneously? If 5 drivers all accept within milliseconds, how does the dispatch service ensure exactly one gets matched without race conditions? I suspect this involves distributed locking (Redis SETNX?) or optimistic concurrency control, but I'm not sure of the exact pattern.

---

## Time spent this week

7 hours

---

## Self-assessment

Rate yourself honestly (1 = still confused, 5 = could explain to someone else):

| Topic | Rating (1-5) |
|-------|-------------|
| Monolith vs microservices trade-offs | 5 |
| What each service in my diagram does | 5 |
| CAP theorem and how it applies | 4 |
| Latency / throughput / availability | 4 |
| Reading architecture diagrams | 5 |
