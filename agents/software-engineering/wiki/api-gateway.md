---
title: API Gateway
summary: Single entry point in front of backend services; routes requests and applies cross-cutting policy.
tags:
  - concept/architecture
  - backend
  - status/evergreen
aliases:
  - Gateway
---

# API Gateway

## Definition

An API gateway is a Pattern that places one entry point in front of backend services. Clients talk to the gateway; the gateway routes each request to the right service.

## How it works

The gateway terminates TLS, authenticates the caller, routes by path or host, and applies cross-cutting policy in one place — most importantly [[rate-limiting|Rate Limiting]] — before forwarding to the upstream service. Counters are commonly kept in [[redis|Redis]].

## Tradeoffs

Centralising policy simplifies clients and services, but the gateway becomes a bottleneck and a single point of failure. Policy that belongs to one service leaks into shared gateway config if it is not kept tidy.

## Examples

All public traffic enters through the gateway: `/api/*` is authenticated and rate-limited, then routed to the owning service. Health checks bypass the gateway and hit services directly.

## Links

- [[rate-limiting|Rate Limiting]] — policy the gateway implements.
- [[redis|Redis]] — tool for shared gateway counters.
- [[ddos-attacks|DDoS Attacks]] — attack class absorbed at the edge.

## Sources

- Internal notes, software-engineering vault.
