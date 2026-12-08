---
title: DDoS Attacks
summary: Distributed denial-of-service attacks that exhaust a service with traffic from many sources.
tags:
  - concept/architecture
  - security
  - status/evergreen
aliases:
  - DDoS
  - Distributed Denial of Service
---

# DDoS Attacks

## Definition

A DDoS attack is an Attack in which many compromised machines flood a target with requests at once, exhausting bandwidth, connections, or application capacity so legitimate users cannot get through. Edge controls such as [[rate-limiting|Rate Limiting]] applied at the [[api-gateway|API Gateway]] absorb part of the flood, but a large volumetric attack also needs upstream filtering.

## Links

- [[rate-limiting|Rate Limiting]] — mitigates request floods at the edge.
- [[api-gateway|API Gateway]] — first enforcement point for flood traffic.
