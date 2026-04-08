SHELL := /bin/bash
COMPOSE := docker compose
STACK := nexus-soc

.PHONY: help up down logs ps build rebuild clean e2e attack bas health seed wait topics ui

help:
	@echo "NEXUS-SOC production test stack"
	@echo ""
	@echo "  make up          bring the full stack up (infra + agents + twin)"
	@echo "  make down        stop everything"
	@echo "  make clean       stop + wipe volumes"
	@echo "  make build       build all images"
	@echo "  make rebuild     no-cache rebuild"
	@echo "  make health      check all component health"
	@echo "  make seed        seed Neo4j, Postgres, Chroma with baseline data"
	@echo "  make attack      run the attacker container against the twin"
	@echo "  make bas         run the BAS scenario suite (profile=test)"
	@echo "  make e2e         up -> wait -> seed -> attack -> bas -> assertions"
	@echo "  make logs svc=X  tail logs for a given service"
	@echo "  make ui          open the SOC UI"

up:
	cp -n .env.example .env || true
	$(COMPOSE) up -d --build
	@echo "[+] stack coming up — run 'make wait && make health'"

wait:
	@echo "[*] waiting for core services..."
	@for i in $$(seq 1 60); do \
	  docker compose ps --format json 2>/dev/null | grep -q '"Health":"healthy"' && break; \
	  sleep 2; \
	done
	@sleep 5

topics:
	$(COMPOSE) run --rm kafka-init

down:
	$(COMPOSE) down

clean:
	$(COMPOSE) down -v --remove-orphans

build:
	$(COMPOSE) build

rebuild:
	$(COMPOSE) build --no-cache

ps:
	$(COMPOSE) ps

logs:
	$(COMPOSE) logs -f --tail=200 $(svc)

health:
	@bash scripts/health_check.sh

seed:
	@bash scripts/seed.sh

attack:
	$(COMPOSE) --profile attack run --rm twin-attacker

bas:
	$(COMPOSE) --profile test run --rm bas-runner

e2e: up wait health seed bas
	@bash scripts/assert_e2e.sh

ui:
	@python -m webbrowser http://localhost:3000 || xdg-open http://localhost:3000 || open http://localhost:3000
