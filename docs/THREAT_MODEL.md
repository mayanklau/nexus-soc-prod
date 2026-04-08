# NEXUS-SOC Test Stack — Threat Model

This stack is a **lab**. It contains intentionally vulnerable components
and simulated attack tooling. The threat model below documents how we
keep the lab contained.

## In-scope components
* Digital Twin targets (`twin-web`, `twin-endpoint`, `twin-db`) — vulnerable
* Attacker container (`twin-attacker`) — runs synthetic payloads
* Simulated firewall (`twin-firewall`) — crosses `twin` and `nexus` networks

## Isolation controls
* All vulnerable targets live on a dedicated `twin` Docker network.
* Attacker container has **no access** to the `nexus` network or the host.
* Only the firewall straddles both networks, exposing only `/block`,
  `/unblock`, `/rules`, `/healthz`.
* No production credentials or data are used; everything is seeded with
  dev placeholders from `.env.example`.
* Host ports exposed are bound to localhost where sensible (adjust
  `docker-compose.yml` for multi-user hosts).

## Out-of-scope / explicit non-goals
* No exploitation of real-world CVEs. The attacker uses benign patterns
  that exercise detection signatures only.
* Not hardened for multi-tenant use. RBAC, mTLS between agents, and
  secrets management are stubbed and left for the GA build.
* No persistence of sensitive data across volumes — `make clean` wipes
  everything.
