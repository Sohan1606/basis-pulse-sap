#!/usr/bin/env bash
# Verify the running BasisPulse stack's shared-file logging pipeline.
# Safe to run against an existing local stack: this script does not stop
# containers and does not delete volumes.
set -Eeuo pipefail
cd "$(dirname "$0")/../.."

fail() {
  printf '[FAIL] %s\n' "$1" >&2
  exit 1
}

for cmd in curl docker jq awk seq; do
  command -v "$cmd" >/dev/null 2>&1 || fail "required command not found: $cmd"
done
docker info >/dev/null 2>&1 || fail 'Docker API is not accessible; enable Docker Desktop WSL integration and use sudo if needed'
docker compose version >/dev/null 2>&1 || fail 'Docker Compose plugin is unavailable in this shell'

printf '%s\n' '=== BasisPulse AI runtime observability verification ==='

ready=0
for _ in $(seq 1 60); do
  if curl -fsS http://127.0.0.1:8000/api/v1/health -o /tmp/basispulse-health.json 2>/dev/null \
    && jq -e '.database == "up" and .logging.file_sink == "ready"' /tmp/basispulse-health.json >/dev/null; then
    ready=1
    break
  fi
  sleep 2
done
[[ "$ready" -eq 1 ]] || fail 'backend/database/file-log health did not become ready'
printf '[PASS] backend healthy, PostgreSQL up, backend file sink ready\n'

sim_health="$(docker compose --env-file .env exec -T sap-workload-sim python -c \
  'import json,urllib.request; print(json.dumps(json.load(urllib.request.urlopen("http://127.0.0.1:8001/health"))))')"
printf '%s' "$sim_health" | jq -e '.status == "ok" and .log_file == "ready"' >/dev/null \
  || fail 'simulator health/file-log sink is not ready'
printf '[PASS] simulator healthcheck and simulator file sink ready\n'

admin_password="$(awk -F= '$1 == "BASISPULSE_ADMIN_PASSWORD" {print substr($0,index($0,"=")+1); exit}' .env | tr -d '\r')"
[[ -n "$admin_password" ]] || fail 'BASISPULSE_ADMIN_PASSWORD missing from .env'
login_json="$(jq -nc --arg password "$admin_password" '{username:"admin",password:$password}')"
token="$(curl -fsS -H 'Content-Type: application/json' -d "$login_json" http://127.0.0.1:8000/api/v1/auth/login | jq -r '.access_token // empty')"
[[ -n "$token" ]] || fail 'backend login failed'
injection="$(curl -fsS -X POST -H "Authorization: Bearer $token" http://127.0.0.1:8000/api/v1/demo/scenarios/st22_tsv_tnew)"
printf '%s' "$injection" | jq -e '.emitted == true and .authenticity == "SIMULATED_SAP_ERP_WORKLOAD"' >/dev/null \
  || fail "simulator did not emit a labelled event: $injection"
printf '[PASS] simulator emitted a SIMULATED_SAP_ERP_WORKLOAD event\n'

docker compose --env-file .env exec -T backend sh -c 'test -s /var/log/basispulse/backend.log' \
  || fail 'backend.log is missing or empty in the shared volume'
docker compose --env-file .env exec -T sap-workload-sim sh -c 'test -s /var/log/basispulse/sap-workload-sim.log' \
  || fail 'sap-workload-sim.log is missing or empty in the shared volume'
printf '[PASS] backend and simulator both wrote log files to the shared applogs volume\n'

loki_query() {
  local selector="$1"
  docker compose --env-file .env exec -T backend python -c \
    'import sys,time,urllib.parse,urllib.request; q=sys.argv[1]; now=time.time_ns(); params=urllib.parse.urlencode({"query":q,"start":str(now-900_000_000_000),"end":str(now),"limit":"100","direction":"backward"}); url="http://loki:3100/loki/api/v1/query_range?"+params; print(urllib.request.urlopen(url,timeout=8).read().decode())' \
    "$selector"
}

backend_selector='{service="backend",authenticity="GENUINE_LOCAL_INFRA"}'
sim_selector='{service="sap-workload-sim",authenticity="SIMULATED_SAP_ERP_WORKLOAD"}'
backend_result='{}'
sim_result='{}'
backend_seen=0
sim_seen=0
for _ in $(seq 1 30); do
  backend_result="$(loki_query "$backend_selector" 2>/dev/null || printf '{}')"
  sim_result="$(loki_query "$sim_selector" 2>/dev/null || printf '{}')"
  if printf '%s' "$backend_result" | jq -e '.data.result | any(.[]; .stream.service == "backend" and .stream.authenticity == "GENUINE_LOCAL_INFRA")' >/dev/null; then
    backend_seen=1
  fi
  if printf '%s' "$sim_result" | jq -e '.data.result | any(.[]; .stream.service == "sap-workload-sim" and .stream.authenticity == "SIMULATED_SAP_ERP_WORKLOAD" and any(.values[]?; .[1] | contains("SIMULATED")))' >/dev/null; then
    sim_seen=1
  fi
  [[ "$backend_seen" -eq 1 && "$sim_seen" -eq 1 ]] && break
  sleep 2
done
[[ "$backend_seen" -eq 1 ]] || fail "backend GENUINE_LOCAL_INFRA stream not found in Loki: $backend_result"
[[ "$sim_seen" -eq 1 ]] || fail "simulator SIMULATED_SAP_ERP_WORKLOAD stream not found in Loki: $sim_result"
printf '[PASS] Loki contains backend logs labelled GENUINE_LOCAL_INFRA\n'
printf '[PASS] Loki contains simulator logs labelled SIMULATED_SAP_ERP_WORKLOAD\n'
printf '%s\n' 'All runtime observability checks passed.'
