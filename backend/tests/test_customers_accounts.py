from fastapi.testclient import TestClient

from tests.conftest import get_auth_headers


def test_customer_and_account_lifecycle(client: TestClient):
    analyst = get_auth_headers(client, "analyst@fraudshield.bank")
    viewer = get_auth_headers(client, "viewer@fraudshield.bank")

    # Viewer cannot create customers
    assert (
        client.post(
            "/api/v1/customers",
            json={
                "full_name": "Blocked Viewer",
                "email": "blocked@example.com",
                "phone": "+1-555-0100",
                "address": "123 Main St",
            },
            headers=viewer,
        ).status_code
        == 403
    )

    # Create customer
    resp = client.post(
        "/api/v1/customers",
        json={
            "full_name": "Alice Morgan",
            "email": "alice.morgan@example.com",
            "phone": "+1-212-555-0188",
            "address": "100 Wall St, New York, NY",
            "risk_category": "medium",
        },
        headers=analyst,
    )
    assert resp.status_code == 201, resp.text
    cust_id = resp.json()["id"]

    # Open two accounts
    acc1 = client.post(
        "/api/v1/accounts",
        json={"customer_id": cust_id, "account_type": "checking", "initial_balance": "15000.00"},
        headers=analyst,
    )
    assert acc1.status_code == 201
    acc2 = client.post(
        "/api/v1/accounts",
        json={"customer_id": cust_id, "account_type": "savings", "initial_balance": "25000.00"},
        headers=analyst,
    )
    assert acc2.status_code == 201

    # Search & filter customers
    listed = client.get("/api/v1/customers?search=Alice&risk_category=medium", headers=viewer)
    assert listed.status_code == 200
    assert listed.json()["total"] == 1
    assert len(listed.json()["items"][0]["accounts"]) == 2

    # Summary endpoint
    summary = client.get(f"/api/v1/customers/{cust_id}", headers=viewer)
    assert summary.status_code == 200
    assert float(summary.json()["total_balance"]) == 40000.00

    # Freeze account
    acc1_id = acc1.json()["id"]
    frozen = client.patch(
        f"/api/v1/accounts/{acc1_id}",
        json={"status": "frozen"},
        headers=analyst,
    )
    assert frozen.status_code == 200
    assert frozen.json()["status"] == "frozen"
