#!/usr/bin/env bash
# Seed Neo4j + Postgres with baseline assets so correlation works.
set -e
echo "[seed] Neo4j baseline graph"
docker compose exec -T neo4j cypher-shell -u neo4j -p "${NEO4J_PASSWORD:-nexus-soc-dev}" <<'CYPHER'
MERGE (h:Host {name:'web.twin.local'}) SET h.ip='10.77.0.10', h.criticality='high';
MERGE (e:Host {name:'ep1.twin.local'}) SET e.ip='10.77.0.20', e.criticality='medium';
MERGE (d:Host {name:'db.twin.local'})  SET d.ip='10.77.0.30', d.criticality='critical';
MERGE (h)-[:COMMUNICATES_WITH]->(d);
MERGE (u:User {name:'root'});
MERGE (u)-[:HAS_ACCOUNT_ON]->(h);
MERGE (u)-[:HAS_ACCOUNT_ON]->(e);
CYPHER
echo "[seed] Postgres sample incident"
docker compose exec -T postgres psql -U nexus -d nexus_soc -c \
  "INSERT INTO incidents (tenant_id,title,severity,mitre_techniques) VALUES ('nexus-dev','Baseline drill','low',ARRAY['T1190']) ON CONFLICT DO NOTHING;"
echo "[seed] done"
