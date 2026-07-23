# Week 7 Reflection

## Walk through the race condition in your own words

If two riders request rides at the same time, two dispatch workers can both read the same driver as online before either worker updates the driver state. Both workers may send that driver a ride request, causing a double booking.

## How does SET NX PX solve the race condition?

`NX` means the lock is only created if it does not already exist, so only one worker can own `driver:lock:{driver_id}`. `PX` adds a millisecond TTL so the lock expires automatically if the worker crashes.

## What happens if the server holding the lock crashes before releasing it?

The lock is not permanent because it has a TTL. After the TTL expires, another dispatch attempt can lock the driver again instead of leaving them stuck forever.

## Why do we use a Lua script to release the lock instead of just DEL?

The Lua script checks that the stored token still matches the worker's token before deleting. That prevents one worker from accidentally deleting another worker's newer lock after the original lock expired and was reacquired.

## Did your 15-second timeout re-match work correctly?

The dispatch loop waits for an accept signal key and then re-matches when it is not present before the timeout. For the local smoke test, auto-accept is enabled so the success path can be verified without waiting on a real driver client.

## What state is the driver in after they decline or time out? Why?

The driver returns to ONLINE so they can be considered for future rides. The trip returns to MATCHING while dispatch tries the next candidate.

## In your own words: why did Uber move away from greedy nearest-driver matching?

Greedy nearest-driver matching can create local decisions that are bad for the whole marketplace. It can send drivers in inefficient directions or starve nearby future demand, while batched matching can optimize across many riders and drivers at once.

## How does this week connect to your Week 1 architecture diagram?

This is the Dispatch Service. It talks to the geospatial driver search, Redis locks/PubSub, trip state storage, and the WebSocket notification path.

## Time spent this week

6 hours

## Self-assessment

| Topic | Rating (1-5) |
|-------|-------------|
| Redis SET NX PX - understand the lock primitive | 4 |
| Atomic lock release with Lua - understand why it is needed | 4 |
| Trip state machine - could implement all transitions from memory | 4 |
| Driver state machine - could implement all transitions from memory | 4 |
| 15-second timeout and re-match - working in my implementation | 4 |
| Greedy vs batched matching - understand the trade-off | 4 |