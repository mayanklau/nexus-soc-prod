#!/usr/bin/env bash
# NEXUS-SOC full-stack health probe.
set -u
echo "=== NEXUS-SOC health ==="
fail=0

check() {
  local label="$1" cmd="$2"
  if eval "$cmd" >/dev/null 2>&1; then
    printf "  [ OK ] %s\n" "$label"
  else
    printf "  [FAIL] %s\n" "$label"; fail=$((fail+1))
  fi
}

check "Kafka topics"      'docker compose exec -T kafka kafka-topics --bootstrap-server kafka:9092 --list | grep -q raw.logs'
check "Redis"             'docker compose exec -T redis redis-cli ping | grep -q PONG'
check "Postgres"          'docker compose exec -T postgres pg_isready -U nexus -d nexus_soc'
check "Neo4j"             'curl -sf http://localhost:7474 >/dev/null'
check "ChromaDB"          'docker compose exec -T chromadb curl -sf http://localhost:8000/api/v1/heartbeat'
check "OpenSearch"        'curl -sf http://localhost:9200/_cluster/health'
check "Control API"       'curl -sf http://localhost:8000/healthz'
check "SOC UI"            'curl -sf http://localhost:3000 >/dev/null'
check "Twin firewall"     'curl -sf http://localhost:8088/healthz'

for port in 9101 9102 9103 9104 9105 9106 9107 9108 9109 9110 9100; do
  check "agent :$port"    "curl -sf http://localhost:${port}/healthz"
done

echo
if [ $fail -eq 0 ]; then
  echo "ALL GREEN"
  exit 0
else
  echo "$fail failing checks"
  exit 1
fi
