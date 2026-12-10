from fastapi.testclient import TestClient

from tests.conftest import get_auth_headers


def test_investigation_workflow_and_alerts(client: TestClient):
    analyst = get_auth_headers(client, "analyst@fraudshield.bank")
    viewer = get_auth_headers(client, "viewer@fraudshield.bank")

    # Create customer + account + suspicious tx
    c = client.post(
        "/api/v1/customers",
        json={
            "full_name": "Risky Client",
            "email": "risky@example.com",
            "phone": "+1-555-0191",
            "address": "99 Broad St, NY",
        },
        headers=analyst,
    ).json()
    a = client.post(
        "/api/v1/accounts",
        json={"customer_id": c["id"], "account_type": "checking", "initial_balance": "30000.00"},
        headers=analyst,
    ).json()
    tx = client.post(
        "/api/v1/transactions",
        json={
            "customer_id": c["id"],
            "account_id": a["id"],
            "amount": "18500.00",
            "transaction_type": "bank_transfer",
            "merchant": "Offshore Wire Clearing",
            "merchant_category": "wire_transfer",
            "location_country": "CY",
            "location_city": "Limassol",
            "latitude": 34.7071,
            "longitude": 33.0226,
            "device_info": "Headless Linux",
            "ip_address": "194.87.139.11",
        },
        headers=analyst,
    ).json()
    inv_id = tx["investigation_id"]
    assert inv_id is not None

    # Alerts generated
    alerts = client.get("/api/v1/alerts", headers=analyst).json()
    assert alerts["total"] >= 1
    alert_id = alerts["items"][0]["id"]
    ack = client.patch(f"/api/v1/alerts/{alert_id}", json={"status": "acknowledged"}, headers=analyst)
    assert ack.status_code == 200
    assert ack.json()["status"] == "acknowledged"

    # Analyst info for assignment
    me = client.get("/api/v1/auth/me", headers=analyst).json()
    assign = client.patch(
        f"/api/v1/investigations/{inv_id}/assign",
        json={"analyst_id": me["id"]},
        headers=analyst,
    )
    assert assign.status_code == 200
    assert assign.json()["case"]["status"] == "under_investigation"

    # Add note
    note = client.post(
        f"/api/v1/investigations/{inv_id}/notes",
        json={"content": "Contacted cardholder; awaiting verification.", "note_type": "comment"},
        headers=analyst,
    )
    assert note.status_code == 201

    # Viewer cannot mutate investigation
    assert (
        client.patch(
            f"/api/v1/investigations/{inv_id}/status",
            json={"status": "confirmed_fraud"},
            headers=viewer,
        ).status_code
        == 403
    )

    # Confirm fraud -> updates transaction status to blocked
    confirmed = client.patch(
        f"/api/v1/investigations/{inv_id}/status",
        json={"status": "confirmed_fraud", "resolution_summary": "Unauthorized wire confirmed."},
        headers=analyst,
    )
    assert confirmed.status_code == 200
    assert confirmed.json()["case"]["status"] == "confirmed_fraud"
    assert len(confirmed.json()["notes"]) >= 3

    tx_after = client.get(f"/api/v1/transactions/{tx['transaction']['id']}", headers=analyst).json()
    assert tx_after["transaction"]["status"] == "blocked"
