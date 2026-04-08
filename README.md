# NEXUS-SOC — Production Test Stack

A full **agentic SOC** environment with a built-in **digital twin** so you
can exercise the entire Detection → Triage → Threat-Intel → Investigation
→ IR → Remediation loop against realistic, safely-contained attacks.

> Target: `EY · AI for Cyber · NEXUS-SOC`
> Scope: production-grade test bench (not a GA deployment)

---

## What's in the box

| Layer | Components |
|---|---|
| **Messaging** | Kafka (Confluent 7.6) + Zookeeper, 16 topics auto-created |
| **State / Memory** | Redis, Neo4j 5 (+APOC), ChromaDB, Postgres 16, OpenSearch 2.15, MinIO |
| **Observability** | Prometheus, Grafana (pre-provisioned dashboard), OTel collector |
| **Data pipeline** | HTTP Log Ingester → Kafka → OCSF Normalizer → `normalized.events` |
| **Agent fleet (11)** | Detection, Triage, Threat Intel, Investigation, IR, Forensics, Compliance, Hunting, Exploitation, Remediation, Orchestrator |
| **Control plane** | FastAPI control API + static SOC UI (nginx) |
| **Digital Twin** | Vulnerable web app, vulnerable endpoint, simulated firewall with REST API, attacker container |
| **BAS runner** | Scenario suite driving end-to-end loop verification |

Everything runs on a single `docker compose` stack on one host. No external
services required. An optional model backend URL is wired for when you
want to plug vLLM / Ollama / TGI in for real inference.

---

## Prerequisites

* Docker 24+ and Docker Compose v2
* 8 CPU cores, 16 GB RAM recommended (12 GB minimum)
* Ports free: `3000 3001 7474 7687 8000 8080 8081 8088 9001 9090 9094 9100-9110 9200`

---

## Quickstart

```bash
unzip nexus-soc-prod.zip
cd nexus-soc-prod
cp .env.example .env        # edit passwords if you like

make up                     # build and start everything
make wait                   # block until core services are healthy
make health                 # should end with ALL GREEN
make seed                   # baseline graph + sample incident
make bas                    # run BAS scenario suite
make e2e                    # up + seed + bas + assertions in one shot
```

Open the SOC console: <http://localhost:3000>
Grafana:               <http://localhost:3001> (anonymous viewer)
Neo4j browser:         <http://localhost:7474>
Control API docs:      <http://localhost:8000/docs>

---

## Running an attack against the twin

The attacker container lives in its own `twin` network — it can only reach
the twin targets, never the host or the internet.

```bash
make attack                 # runs SQLi, XSS, path traversal, SSH brute, …
make logs svc=detection-agent
make logs svc=remediation-agent
curl http://localhost:8088/rules     # firewall blocklist
curl http://localhost:8000/incidents # open incidents
```

Expected loop:
1. Attacker hits twin-web.
2. Twin targets emit logs → ingester → `raw.logs`.
3. Normalizer → `normalized.events`.
4. Detection agent flags → `detections.raw`.
5. Triage scores → `detections.triaged`.
6. Threat intel enriches → `alerts.enriched`.
7. Investigation opens an incident → `incidents.open`.
8. IR requests containment → `remediation.requested`.
9. Remediation calls the twin firewall → attacker IP is blocked.
10. Firewall logs the block back into `raw.logs` (closing the loop).

---

## Plugging in real models

All agent handlers are pure Python — swap the rule-based stubs in
`agents/*/main.py` for calls to your SLMs. The environment variables
`MODEL_BACKEND_URL` and `MODEL_BACKEND_KIND` are already threaded through
`.env`. Recommended: point them at a local vLLM / Ollama serving the
per-agent SLMs from your continued-pretraining pipeline (Qwen2.5 /
SmolLM2 / Pythia).

---

## Layout

```
nexus-soc-prod/
├── docker-compose.yml       full stack
├── Makefile                 entry points
├── .env.example
├── infra/postgres-init.sql  relational schema
├── agents/                  agent fleet (shared image + 11 entrypoints)
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── _common/base_agent.py
│   ├── detection/ triage/ threat_intel/ investigation/ ir/
│   ├── remediation/ forensics/ hunting/ exploitation/
│   ├── compliance/ orchestrator/
├── orchestrator/            control-plane FastAPI (api.py)
├── frontend/                nginx + static SOC console
├── digital-twin/
│   ├── targets/             vulnerable web + endpoint
│   ├── firewall/            simulated firewall w/ REST + Kafka
│   └── attacker/            red-team container
├── data-pipeline/
│   ├── ingester/            HTTP → Kafka
│   └── normalizer/          Kafka → OCSF → Kafka
├── monitoring/              prometheus, grafana, otel
├── bas/                     breach-and-attack simulation runner
├── scripts/                 health_check, seed, assert_e2e
├── tests/                   pytest integration + YAML BAS scenarios
└── docs/                    ARCHITECTURE, RUNBOOK, THREAT_MODEL
```

---

## Notes & caveats

* The twin is **deliberately vulnerable** — never expose it outside the
  `twin` Docker network.
* Agents ship with rule-based handlers so the whole loop is deterministic
  and testable without any model weights. Swap them for your SLMs later.
* Passwords in `.env.example` are dev-only placeholders; rotate before
  reusing elsewhere.
* HITL gating: alerts with `risk_score >= 80` require approval via the
  control API's `/hitl/callback` endpoint before remediation executes.

---

See `docs/ARCHITECTURE.md` for the full topology and `docs/RUNBOOK.md`
for on-call playbooks.
