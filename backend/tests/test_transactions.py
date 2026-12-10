from fastapi.testclient import TestClient

from tests.conftest import get_auth_headers


def _create_customer_and_account(client: TestClient, headers: dict, balance: str = "50000.00"):
    c = client.post(
        "/api/v1/customers",
        json={
            "full_name": "Jordan Vance",
            "email": "jordan.vance@example.com",
            "phone": "+1-415-555-0199",
            "address": "10 Market St, San Francisco, CA",
            "risk_category": "low",
        },
        headers=headers,
    ).json()
    a = client.post(
        "/api/v1/accounts",
        json={"customer_id": c["id"], "account_type": "checking", "initial_balance": balance},
        headers=headers,
    ).json()
    return c["id"], a["id"]


def test_transaction_creation_balance_consistency_and_scoring(client: TestClient):
    analyst = get_auth_headers(client, "analyst@fraudshield.bank")
    cust_id, acc_id = _create_customer_and_account(client, analyst, "20000.00")

    # 1. Legitimate low-risk card payment
    tx1 = client.post(
        "/api/v1/transactions",
        json={
            "customer_id": cust_id,
            "account_id": acc_id,
            "amount": "120.50",
            "transaction_type": "card_payment",
            "merchant": "Whole Foods Market",
            "merchant_category": "groceries",
            "location_country": "US",
            "location_city": "San Francisco",
            "latitude": 37.7749,
            "longitude": -122.4194,
        },
        headers=analyst,
    )
    assert tx1.status_code == 201, tx1.text
    d1 = tx1.json()
    assert d1["fraud_prediction"] is not None
    assert 0 <= d1["fraud_prediction"]["risk_score"] <= 100
    assert len(d1["fraud_prediction"]["detection_reasons"]) >= 1

    # Verify balance updated atomically
    summary = client.get(f"/api/v1/customers/{cust_id}", headers=analyst).json()
    assert float(summary["total_balance"]) == 19879.50

    # 2. High-risk foreign large crypto transfer -> triggers flagged + alert + investigation (not confirmed_fraud)
    tx2 = client.post(
        "/api/v1/transactions",
        json={
            "customer_id": cust_id,
            "account_id": acc_id,
            "amount": "14500.00",
            "transaction_type": "bank_transfer",
            "merchant": "Global Crypto Exchange",
            "merchant_category": "crypto",
            "location_country": "NG",
            "location_city": "Lagos",
            "latitude": 6.5244,
            "longitude": 3.3792,
            "device_info": "Unknown Tor Browser",
            "ip_address": "185.220.101.44",
        },
        headers=analyst,
    )
    assert tx2.status_code == 201, tx2.text
    d2 = tx2.json()
    assert d2["fraud_prediction"]["risk_score"] >= 60
    assert d2["fraud_prediction"]["risk_category"] in ("high", "critical")
    assert d2["transaction"]["status"] == "flagged"
    assert d2["investigation_id"] is not None
    assert d2["investigation_status"] == "open"

    # 3. Insufficient funds rejected cleanly
    tx3 = client.post(
        "/api/v1/transactions",
        json={
            "customer_id": cust_id,
            "account_id": acc_id,
            "amount": "90000.00",
            "transaction_type": "withdrawal",
            "merchant": "ATM",
        },
        headers=analyst,
    )
    assert tx3.status_code == 400

    # 4. Filters and pagination
    tx_list = client.get("/api/v1/transactions?status=flagged&page=1&page_size=10", headers=analyst)
    assert tx_list.status_code == 200
    assert tx_list.json()["total"] == 1
