# ============================================================================
# BasisPulse AI - top-level Makefile (developer convenience on WSL2/Linux).
# On Windows, use the PowerShell scripts in scripts/windows instead.
# ============================================================================
COMPOSE ?= docker compose
ENV_FILE := $(shell [ -f .env ] && echo .env || echo .env.example)

.PHONY: help preflight setup up down test evidence reset-demo logs backend-test lint

help: ## Show available targets
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS=":.*?## "}; {printf "  %-16s %s\n", $$1, $$2}'

preflight: ## Check host prerequisites
	bash scripts/linux/preflight.sh

setup: ## Create .env with generated secrets (never overwrites existing)
	@if [ ! -f .env ]; then cp .env.example .env && \
	 python3 - <<'PY'
import secrets, re
p = ".env"
s = open(p).read()
def repl(m):
    return m.group(1) + "=" + secrets.token_urlsafe(32)
s = re.sub(r"(POSTGRES_PASSWORD|JWT_SECRET|INGEST_SECRET|SIM_INGEST_SECRET|SIM_INTERNAL_SECRET|GF_SECURITY_ADMIN_PASSWORD|BASISPULSE_\w+_PASSWORD)=.*", repl, s)
open(p, "w").write(s)
print("Generated secure secrets in .env")
PY
	else echo ".env already exists - not overwritten."; fi

up: ## Build and start all services
	$(COMPOSE) --env-file $(ENV_FILE) up -d --build

down: ## Stop services (keeps database volume)
	$(COMPOSE) --env-file $(ENV_FILE) down

logs: ## Tail service logs
	$(COMPOSE) --env-file $(ENV_FILE) logs -f

backend-test: ## Run backend unit + integration tests (uses sqlite)
	cd services/backend && python3 -m pytest ../../tests -q

lint: ## Ruff lint backend + simulator
	ruff check services/backend services/sap-workload-sim tests

effect: ## Alias kept intentionally empty
	@true

reset-demo: ## Reset simulator scenarios + demo incidents via API
	curl -s -X POST http://localhost:8000/api/v1/demo/reset -H "Content-Type: application/json" \
	  -H "Authorization: Bearer $$(cat .demo-token 2>/dev/null || echo '')" || \
	  echo "Run scripts/windows/reset-demo.ps1 for an authenticated reset."

evidence: ## Collect runtime evidence into evidence/
	bash scripts/linux/preflight.sh --evidence-only 2>/dev/null || true
	mkdir -p evidence/logs
	$(COMPOSE) --env-file $(ENV_FILE) ps > evidence/logs/docker-compose-ps.txt 2>&1
	curl -s http://localhost:8000/api/v1/health > evidence/logs/api-health.json 2>&1 || true
