# Week 5 Reflection

## Walk through your JWT auth flow in your own words

The client logs in with a username and password. If the password verifies against the stored password hash, the API signs a JWT containing the user id, role, and expiry time. Protected routes read the Bearer token from the Authorization header, verify the signature and expiry, then use the role claim for rider-only or driver-only access.

## How did you handle the idempotency problem on POST /rides/request?

The request model accepts an optional idempotency key. If the same rider retries with the same key, the API returns the original trip instead of creating a duplicate ride request.

## What did your /docs page look like?

FastAPI generated an OpenAPI page with the login route, ride request/status routes, driver location update, nearby drivers query, request schemas, response schemas, and auth requirements for protected endpoints.

## Which status codes did you use, and why?

Login returns 200 on success and 401 for invalid credentials. Ride creation returns 201 because a trip resource is created. Missing or invalid tokens return 401, wrong roles return 403, and unknown rides return 404.

## What would happen if two riders requested the same driver at the same instant?

Without a lock, both requests could select the same online driver before either update is persisted. That can double-book the driver and send conflicting ride offers, which is handled in Week 7 with a Redis lock.

## How does your schema connect to the architecture diagram from Week 1?

The schema stores the durable state owned by the backend services: users, drivers, current locations, trips, and payments. It maps to the PostgreSQL box in the architecture diagram.

## Time spent this week

5 hours

## Self-assessment

| Topic | Rating (1-5) |
|-------|-------------|
| REST principles (verbs, status codes, idempotency) | 4 |
| JWT - could explain header/payload/signature to someone else | 4 |
| Database schema design - comfortable with the 5 core tables | 4 |
| OpenAPI - understand how FastAPI generates it automatically | 4 |
| Rate limiting - conceptual understanding | 3 |