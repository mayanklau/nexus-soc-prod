# NEXUS-SOC Test Stack — Runbook

## Common operations

### Rebuild one service
```bash
docker compose up -d --build detection-agent
```

### Tail a specific agent
```bash
make logs svc=triage-agent
```

### Produce a test event directly to Kafka
```bash
docker compose exec kafka kafka-console-producer \
  --bootstrap-server kafka:9092 --topic raw.logs
> {"source":"manual","src_ip":"203.0.113.13","message":"test sqli 1' OR 1=1--"}
```

### Inspect a topic
```bash
docker compose exec kafka kafka-console-consumer \
  --bootstrap-server kafka:9092 --topic incidents.open --from-beginning
```

### Force a full reset
```bash
make clean && make up && make e2e
```

## HITL approval (manual)
When an alert scores ≥80, remediation parks in `awaiting_hitl`. Approve:

```bash
curl -X POST http://localhost:8000/hitl/callback \
  -H 'content-type: application/json' \
  -d '{"incident_id":"<id>","action":"block_ip","target":"203.0.113.13","approved_by":"mayank"}'
```

## Troubleshooting

| Symptom | Fix |
|---|---|
| Kafka never healthy | Give Docker 16GB memory. Restart stack. |
| Agents can't reach Kafka | Verify `KAFKA_BOOTSTRAP=kafka:9092` inside agent containers. |
| Neo4j `cypher-shell` auth fails | `echo $NEO4J_PASSWORD` — must match `.env`. |
| UI shows no incidents | `make bas` first — the pipeline is idle on a fresh stack. |
| Firewall not blocking | Check `remediation-agent` logs; `requires_hitl` may be true. |
