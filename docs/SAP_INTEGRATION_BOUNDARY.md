# BasisPulse AI - SAP Integration Boundary (genuine vs simulated)

This document is the authoritative statement of what in this project touches **real SAP** - and what does not.

## Summary

**Nothing in this repository connects to a real SAP system.** All SAP-style ERP events are produced by `services/sap-workload-sim` and are labelled `SIMULATED_SAP_ERP_WORKLOAD` at generation, enforced at ingest, and displayed in the UI with a distinct badge.

## The four authenticity categories

| Label | Meaning | Present in this project? |
|---|---|---|
| `GENUINE_LOCAL_INFRA` | Telemetry from this project's own Linux/Docker/PostgreSQL/FastAPI/Grafana stack (health, metrics, container logs) | **Yes - real** |
| `GENUINE_SAP_CLOUD_CONNECTOR` | Logs/telemetry from an actual SAP Cloud Connector installation | **No** |
| `GENUINE_SAP_BTP` | Telemetry from an authenticated SAP BTP subaccount | **No** |
| `SIMULATED_SAP_ERP_WORKLOAD` | Synthetic SAP-style events from the bundled simulator | **Yes - always labelled** |

## Enforcement points

1. **Simulator**: `authenticity` is a hard-coded constant (`SIMULATED_SAP_ERP_WORKLOAD`) in `services/sap-workload-sim/app/main.py` - it cannot emit any other label.
2. **Backend ingest** (`services/backend/app/routers/ingest.py`): any event carrying a SAP `transaction_code`/`error_code` with a non-simulated label is rejected with HTTP 422.
3. **UI**: `AuthenticityBadge` renders simulated incidents with a distinct dashed purple badge; the Demo Lab warns on every card.
4. **Monitoring**: the simulator writes `sap-workload-sim.log`; Alloy tails that file and attaches `authenticity="SIMULATED_SAP_ERP_WORKLOAD"`. Backend logs are a separate `GENUINE_LOCAL_INFRA` stream. The runtime CI job queries Loki to verify both labels; the Docker socket is not used.
5. **Tests**: `test_ingest_rejects_mislabeled_sap_event`, `test_prompt_injection_event_never_creates_action`.

## What genuinely integrates with SAP today

- Nothing at runtime. The platform is **integration-ready**: the ingest API, authenticity labels, and the reserved `GENUINE_SAP_CLOUD_CONNECTOR` / `GENUINE_SAP_BTP` categories form the adapter seam.

## What needs a real SAP tenant (future work)

- SAP BTP trial subaccount -> real `GENUINE_SAP_BTP` telemetry (destinations, connectivity, audit log service).
- SAP Cloud Connector installed on a host with an SAP backend -> real `GENUINE_SAP_CLOUD_CONNECTOR` logs (connection maps, tunnel status).
- SAP S/4HANA / ECC system -> real ST22 dumps, SM21 logs, SM37 job logs, SM58 queues, HANA traces. Requires an SAP license / CAL / trial tenant, which this project deliberately does not provision.

## Simulator scenario catalogue (all SIMULATED)

`st22_tsv_tnew`, `st22_timeout`, `st22_dbsql`, `sm37_job_failed`, `sm58_trfc`, `hana_indexserver_mem`, `db_connectivity`, `service_unavailable`, `injection_probe`.

The runbooks (`RB-ST22-MEMORY`, etc.) are generic SAP Basis educational guidance written from public concepts - they are not licensed SAP content and not output of a real system.

## Research status of free SAP offerings (checked at build time)

- **SAP BTP Trial**: trial accounts have been intermittently unavailable/paused by SAP; availability changes over time. Check https://developers.sap.com and https://account.hanatrial.ondemand.com at the time you want to use it. A trial requires an SAP account but no credit card.
- **SAP Cloud Connector**: free to download from SAP for customers/partners (SAP universal ID login required); runs on-prem and connects to BTP - it does not expose your systems by itself.
- **SAP Business Accelerator Hub (Hub APIs)**: free sandbox APIs for many SAP products with a free SAP account; some require product-specific sandbox access.
- **SAP Learning (learning.sap.com)**: free courses and some hands-on trial systems (e.g., via SAP Learning Hub / trial systems in selected courses).
- **SAP S/4HANA Cloud trial**: availability is announced on SAP Community/Developers; currently not a stable always-on offering.

If/when a genuine BTP trial is available, the manual adapter procedure is: create subaccount -> deploy nothing -> install Cloud Connector -> pair -> collect its `cloud-connector.log` -> ship with label `GENUINE_SAP_CLOUD_CONNECTOR` via a collector that calls `POST /api/v1/ingest`. The code seam for this already exists; no core changes needed.
