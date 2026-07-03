from fastapi.testclient import TestClient

from backend.app.main import app

client = TestClient(app)


def test_register_and_login_flow():
    register_payload = {"email": "demo@bank.com", "password": "P@ssw0rd123", "full_name": "Demo Analyst"}
    register_response = client.post("/auth/register", json=register_payload)
    assert register_response.status_code == 200

    login_response = client.post(
        "/auth/login",
        data={"username": register_payload["email"], "password": register_payload["password"]},
        headers={"content-type": "application/x-www-form-urlencoded"},
    )
    assert login_response.status_code == 200
    body = login_response.json()
    assert "access_token" in body
    assert body["token_type"] == "bearer"


def test_regulation_and_workflow_creation_are_persisted():
    register_response = client.post(
        "/auth/register",
        json={"email": "ops@bank.com", "password": "P@ssw0rd123", "full_name": "Ops User"},
    )
    assert register_response.status_code == 200

    login_response = client.post(
        "/auth/login",
        data={"username": "ops@bank.com", "password": "P@ssw0rd123"},
        headers={"content-type": "application/x-www-form-urlencoded"},
    )
    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    regulation_response = client.post(
        "/api/regulations",
        headers=headers,
        json={"title": "Basel III Update", "issuer": "ECB", "jurisdiction": "EU", "summary": "Updated liquidity controls"},
    )
    assert regulation_response.status_code == 200
    regulation = regulation_response.json()
    assert regulation["title"] == "Basel III Update"

    work_order_response = client.post(
        "/api/work-orders",
        headers=headers,
        json={"title": "Add evidence trail", "description": "Update evidence collection", "regulation_id": regulation["id"], "priority": "high"},
    )
    assert work_order_response.status_code == 200
    work_order = work_order_response.json()
    assert work_order["title"] == "Add evidence trail"


def test_assistant_and_gap_analysis_endpoints_work():
    register_response = client.post(
        "/auth/register",
        json={"email": "assistant@bank.com", "password": "P@ssw0rd123", "full_name": "Assistant User"},
    )
    assert register_response.status_code == 200

    login_response = client.post(
        "/auth/login",
        data={"username": "assistant@bank.com", "password": "P@ssw0rd123"},
        headers={"content-type": "application/x-www-form-urlencoded"},
    )
    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    assistant_response = client.post(
        "/api/assistant/query",
        headers=headers,
        json={"query": "What is the highest risk gap?"},
    )
    assert assistant_response.status_code == 200
    assistant_body = assistant_response.json()
    assert "answer" in assistant_body

    gap_response = client.post("/api/gap-analysis/run", headers=headers)
    assert gap_response.status_code == 200
    gap_body = gap_response.json()
    assert "findings" in gap_body


def test_policy_control_mapping_and_audit_report_endpoints_work():
    login_response = client.post(
        "/auth/login",
        data={"username": "admin@bank.com", "password": "AdminPass123!"},
        headers={"content-type": "application/x-www-form-urlencoded"},
    )
    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    tenant_response = client.post(
        "/api/tenants",
        headers=headers,
        json={"name": "Northwind Bank", "region": "MEA", "jurisdictions": ["UAE", "KSA"]},
    )
    assert tenant_response.status_code == 200
    tenant = tenant_response.json()
    assert tenant["name"] == "Northwind Bank"

    policy_response = client.post(
        "/api/policies",
        headers=headers,
        json={"title": "AML Policy", "version": "v2", "status": "active", "tenant_id": tenant["id"]},
    )
    assert policy_response.status_code == 200
    control_response = client.post(
        "/api/controls",
        headers=headers,
        json={"name": "PEP Screening Control", "type": "system", "system_ref": "pep-screen-01", "tenant_id": tenant["id"]},
    )
    assert control_response.status_code == 200

    mapping_response = client.post(
        "/api/control-mappings",
        headers=headers,
        json={"policy_id": policy_response.json()["id"], "control_id": control_response.json()["id"], "confidence": 0.91, "notes": "Maps AML policy to screening control"},
    )
    assert mapping_response.status_code == 200

    audit_report_response = client.get("/api/audit/report", headers=headers)
    assert audit_report_response.status_code == 200
    audit_report = audit_report_response.json()
    assert audit_report["total_events"] >= 1
