---
title: Rate Limiting
summary: Pattern that caps how many requests a client may make in a window, protecting capacity and fairness.
tags:
  - concept/architecture
  - security
  - status/evergreen
aliases:
  - Throttling
---

# Rate Limiting

## Definition

Rate limiting (also called throttling) is a Pattern that caps how many requests a client — a user, API key, IP, or service — may make within a time window. Requests beyond the cap are rejected or delayed, usually with `429 Too Many Requests`.

## How it works

A counter per client is kept in a fast store such as [[redis|Redis]] and checked on every request, most often at the [[api-gateway|API Gateway]]. Common algorithms are fixed window, sliding window, token bucket, and leaky bucket. When the limit is exceeded the gateway returns `429` with a `Retry-After` hint instead of forwarding the request.

## Tradeoffs

Protects capacity and fairness and mitigates abuse, but a badly tuned limit rejects legitimate bursts. Distributed counters add latency and a dependency on the store, and limits that are too generous do nothing against a [[ddos-attacks|DDoS Attacks]] flood.

## Examples

An API gateway allows 100 requests per minute per API key. A client that sends 101 requests in a minute receives `429` for the rest of the window. A login endpoint uses a stricter per-IP limit to slow credential stuffing.

## Links

- [[api-gateway|API Gateway]] — implements rate limiting at the edge.
- [[ddos-attacks|DDoS Attacks]] — attack class that rate limiting helps mitigate.
- [[redis|Redis]] — tool commonly used for distributed counters.

## Sources

- Internal notes, software-engineering vault.
