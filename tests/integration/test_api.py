"""Integration tests: full ingest -> incident -> RCA -> guarded remediation flow."""
from tests.conftest import INGEST_HEADERS, ingest_simulated_event


def test_health_endpoint(client):
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    body = r.json()
    assert body["service"] == "basispulse-backend"
    assert body["database"] == "up"
    assert body["ai"]["method"] == "DETERMINISTIC_FALLBACK"  # AI disabled in tests


def test_protected_endpoint_requires_token(client):
    assert client.get("/api/v1/overview").status_code == 401
    assert client.get("/api/v1/incidents").status_code == 401
    assert client.get("/api/v1/runbooks").status_code == 401
    assert client.get("/api/v1/audit").status_code == 401


def test_bad_login_rejected(client):
    r = client.post("/api/v1/auth/login", json={"username": "admin", "password": "wrong"})
    assert r.status_code == 401


def test_ingest_requires_secret(client):
    r = client.post("/api/v1/ingest", json={"source_service": "x", "authenticity": "GENUINE_LOCAL_INFRA", "message": "hi"})
    assert r.status_code == 401
    r = client.post("/api/v1/ingest", headers={"X-Ingest-Secret": "nope"}, json={"source_service": "x", "authenticity": "GENUINE_LOCAL_INFRA", "message": "hi"})
    assert r.status_code == 401


def test_ingest_rejects_mislabeled_sap_event(client):
    """A SAP transaction code submitted as genuine infra must be refused (422)."""
    r = client.post(
        "/api/v1/ingest",
        headers=INGEST_HEADERS,
        json={
            "source_service": "rogue-collector",
            "authenticity": "GENUINE_LOCAL_INFRA",
            "transaction_code": "ST22",
            "error_code": "TSV_TNEW_PAGE_ALLOC_FAILED",
            "message": "fake genuine SAP dump",
        },
    )
    assert r.status_code == 422


def test_ingest_validates_payload(client):
    r = client.post("/api/v1/ingest", headers=INGEST_HEADERS, json={"source_service": "x", "authenticity": "NOT_A_LABEL", "message": "hi"})
    assert r.status_code == 422
    r = client.post("/api/v1/ingest", headers=INGEST_HEADERS, json={"source_service": "x", "authenticity": "GENUINE_LOCAL_INFRA", "message": ""})
    assert r.status_code == 422


def test_full_incident_lifecycle(client, admin_headers, viewer_headers):
    # 1. Inject simulated ST22 memory dump
    r = ingest_simulated_event(
        client,
        "Short dump: TSV_TNEW_PAGE_ALLOC_FAILED in program SAPMSSY0 (simulated)",
        "TSV_TNEW_PAGE_ALLOC_FAILED",
        txn="ST22",
    )
    assert r.status_code == 201
    body = r.json()
    assert body["classified"] is True
    assert body["severity"] == "CRITICAL"
    assert body["runbook_codes"] == ["RB-ST22-MEMORY"]
    iid = body["incident_id"]
    assert iid

    # 2. Incident visible in list with correct authenticity label
    r = client.get("/api/v1/incidents", headers=admin_headers)
    assert r.status_code == 200
    found = [i for i in r.json()["items"] if i["id"] == iid]
    assert found and found[0]["authenticity"] == "SIMULATED_SAP_ERP_WORKLOAD"

    # 3. RCA analysis works without any AI (deterministic fallback)
    r = client.post(f"/api/v1/incidents/{iid}/analyze", headers=admin_headers)
    assert r.status_code == 200
    rca = r.json()
    assert rca["inference_method"] == "DETERMINISTIC_FALLBACK"
    assert "memory" in rca["classification"].lower()
    assert rca["troubleshooting_steps"]
    assert "RB-ST22-MEMORY" in rca["runbook_codes"]

    # 4. Detail includes events and rca
    r = client.get(f"/api/v1/incidents/{iid}", headers=admin_headers)
    assert r.status_code == 200
    assert r.json()["rca"] is not None
    assert len(r.json()["events"]) >= 1

    # 5. Remediation without approval -> 403
    r = client.post(f"/api/v1/incidents/{iid}/remediate", headers=admin_headers, json={"action": "CLOSE_INCIDENT", "approve": False})
    assert r.status_code == 403

    # 6. Viewer cannot remediate at all -> 403
    r = client.post(f"/api/v1/incidents/{iid}/remediate", headers=viewer_headers, json={"action": "CLOSE_INCIDENT", "approve": True})
    assert r.status_code == 403

    # 7. Non-allow-listed action -> 422
    r = client.post(f"/api/v1/incidents/{iid}/remediate", headers=admin_headers, json={"action": "RUN_SHELL", "approve": True})
    assert r.status_code == 422

    # 8. VERIFY_DB with approval succeeds (no simulator dependency)
    r = client.post(f"/api/v1/incidents/{iid}/remediate", headers=admin_headers, json={"action": "VERIFY_DB", "approve": True, "note": "test"})
    assert r.status_code == 200
    assert r.json()["remediation"]["status"] == "EXECUTED"

    # 9. CLOSE_INCIDENT with approval closes the incident
    r = client.post(f"/api/v1/incidents/{iid}/remediate", headers=admin_headers, json={"action": "CLOSE_INCIDENT", "approve": True})
    assert r.status_code == 200
    assert r.json()["incident_status"] == "CLOSED"

    # 10. Audit trail recorded the events
    r = client.get("/api/v1/audit", headers=admin_headers)
    assert r.status_code == 200
    actions = [a["action"] for a in r.json()]
    assert any("REMEDIATE" in a for a in actions)
    assert any(a == "ANALYZE_INCIDENT" for a in actions)


def test_viewer_cannot_read_audit(client, viewer_headers, admin_headers):
    assert client.get("/api/v1/audit", headers=viewer_headers).status_code == 403
    assert client.get("/api/v1/audit", headers=admin_headers).status_code == 200


def test_runbooks_listed(client, admin_headers):
    r = client.get("/api/v1/runbooks", headers=admin_headers)
    assert r.status_code == 200
    codes = [rb["code"] for rb in r.json()]
    for expected in ["RB-ST22-MEMORY", "RB-SM37-JOB", "RB-SM58-TRFC", "RB-HANA-MEM", "RB-DB-CONNECT", "RB-SVC-AVAIL"]:
        assert expected in codes


def test_overview_shape(client, admin_headers):
    r = client.get("/api/v1/overview", headers=admin_headers)
    assert r.status_code == 200
    body = r.json()
    assert "totals" in body and "incidents_by_authenticity" in body
    assert body["inference_method"] == "DETERMINISTIC_FALLBACK"


def test_metrics_endpoint_exposes_real_counters(client, admin_headers):
    client.get("/api/v1/overview", headers=admin_headers)
    r = client.get("/metrics")
    assert r.status_code == 200
    assert "basispulse_http_requests_total" in r.text
    assert "basispulse_database_up" in r.text


def test_demo_scenario_catalog(client, admin_headers):
    r = client.get("/api/v1/demo/scenarios", headers=admin_headers)
    assert r.status_code == 200
    ids = [s["id"] for s in r.json()["scenarios"]]
    assert "st22_tsv_tnew" in ids and "injection_probe" in ids


def test_reanalysis_replaces_rca(client, admin_headers):
    """Analyzing the same incident twice must succeed (report is replaced, not duplicated)."""
    r = ingest_simulated_event(client, "Background job ZTEST2 failed (simulated)", "SM37_JOB_FAILED", txn="SM37", severity="MAJOR")
    iid = r.json()["incident_id"]
    first = client.post(f"/api/v1/incidents/{iid}/analyze", headers=admin_headers)
    second = client.post(f"/api/v1/incidents/{iid}/analyze", headers=admin_headers)
    assert first.status_code == 200 and second.status_code == 200
    detail = client.get(f"/api/v1/incidents/{iid}", headers=admin_headers).json()
    assert detail["rca"] is not None and detail["rca"]["id"] == second.json()["id"]
