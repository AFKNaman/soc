# Week 6 Reflection

## Did your two-server test pass? Describe what happened

The server uses Redis Pub/Sub channels named `trip:{trip_id}` so a driver connected to one process can publish updates that a rider connected to another process receives. The implementation also has a local fallback for development when Redis is not running.

## In your own words: why does the system break without Redis Pub/Sub?

Without Pub/Sub, each server process only knows about its own WebSocket connections. If the driver is connected to Server 1 and the rider is connected to Server 2, in-memory state cannot cross that process boundary.

## Why do we throttle to every 3 seconds instead of broadcasting every GPS tick?

Broadcasting every raw GPS tick increases network traffic, server work, Redis messages, and client rendering load. A 3-second interval is frequent enough for a live map while keeping load predictable.

## What happens to a rider who disconnects and reconnects mid-trip?

The old WebSocket is removed from the trip room. When the rider reconnects, they rejoin the same trip channel and receive future updates; a production system would also send the latest known driver location immediately after reconnect.

## Describe the WebSocket handshake in your own words

The client starts with an HTTP request that asks to upgrade the connection using the Upgrade and Connection headers. If the server accepts, it responds with 101 Switching Protocols and the connection becomes a persistent WebSocket.

## How does this connect to the Week 1 architecture diagram?

This is part of the real-time driver/rider communication path. It connects driver location updates to riders through the backend service and Redis Pub/Sub.

## Time spent this week

5 hours

## Self-assessment

| Topic | Rating (1-5) |
|-------|-------------|
| HTTP polling vs SSE vs WebSockets - know the trade-offs | 4 |
| WebSocket handshake - understand HTTP Upgrade | 4 |
| Ping/pong keepalive - understand why it is needed | 3 |
| Redis Pub/Sub - understand how it enables horizontal scaling | 4 |
| Throttling - understand why and how to implement it | 4 |