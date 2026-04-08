# NEXUS-SOC Test Stack — Architecture

## Topology

```
                 ┌──────────────────────────────┐
                 │        SOC UI (nginx)        │  :3000
                 └────────────────┬─────────────┘
                                  │
                 ┌────────────────▼─────────────┐
                 │      Control API (FastAPI)   │  :8000
                 └────────┬────────────┬────────┘
                          │            │
                 ┌────────▼──────┐  ┌──▼──────────┐
                 │   Postgres    │  │   Kafka     │
                 └───────────────┘  └──┬─────┬────┘
                                       │     │
                 ┌─────────────────────▼─┐ ┌─▼────────────────┐
                 │   Data Pipeline       │ │  Agent Fleet     │
                 │   ingester→normalizer │ │  (11 services)   │
                 └─────────┬─────────────┘ └──────────┬───────┘
                           │                          │
       ┌───────────────────┴────────────┐   ┌─────────▼────────┐
       │         Digital Twin           │   │  Memory Stack    │
       │   web / endpoint / firewall /  │   │  Redis / Neo4j / │
       │   attacker                     │   │  Chroma / OS     │
       └────────────────────────────────┘   └──────────────────┘
```

## Kafka topic graph

```
raw.logs ──► normalized.events ──► detections.raw ──► detections.triaged
                                                           │
                                                           ▼
                                                   alerts.enriched
                                                           │
                                                           ▼
                                                   incidents.open
                                                           │
                                                           ▼
                                                  remediation.requested
                                                           │
                                                 (HITL gate if risk≥80)
                                                           │
                                                           ▼
                                                  remediation.approved
                                                           │
                                                           ▼
                                                  remediation.executed
```

Side channels: `forensics.jobs`, `hunt.queries`, `compliance.events`,
`exploit.findings`, `orchestrator.commands`, `orchestrator.audit`.

## Agent contracts

Every agent inherits `BaseAgent` and overrides `handle(event) -> dict|None`.
The base class provides:

* Kafka consumer + producer with retry
* Structured logs + Prometheus metrics at `:9100/metrics`
* `/healthz` + `/invoke` for direct testing
* Graceful shutdown on SIGTERM

## Memory mapping (when you wire real models in)

| Tier | Backend | Used by |
|---|---|---|
| Short-term / cache | Redis | triage, threat_intel |
| Vector (Bead Memory) | ChromaDB | investigation, hunting |
| Graph (attack chain) | Neo4j | investigation, ir |
| Relational state | Postgres | control api, incidents, audit |
| Hot log store | OpenSearch | hunting, forensics |
| Object store | MinIO | forensics artifacts |
