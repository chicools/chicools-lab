---
title: Redis
summary: In-memory data store used for fast shared counters, caching, and queues.
tags:
  - concept/architecture
  - backend
  - status/evergreen
aliases:
  - Redis Store
---

# Redis

## Definition

Redis is a Tool: an in-memory data store that keeps counters, cache entries, and queues in RAM so many service instances can share them with very low latency. In this vault it is the usual backing store for distributed [[rate-limiting|Rate Limiting]] counters checked at the [[api-gateway|API Gateway]].

## Links

- [[rate-limiting|Rate Limiting]] — uses Redis for distributed counters.
- [[api-gateway|API Gateway]] — reads Redis counters on the request path.
