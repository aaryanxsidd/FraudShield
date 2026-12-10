from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.services.seed_service import seed_platform
from tests.conftest import get_auth_headers


def test_sql_analytics_and_audit_logs(client: TestClient, db_session: Session):
    seed_platform(db_session, tx_count=40)
    viewer = get_auth_headers(client, "viewer@fraudshield.bank")
    admin = get_auth_headers(client, "admin@fraudshield.bank")

    ov = client.get("/api/v1/analytics/overview", headers=viewer)
    assert ov.status_code == 200, ov.text
    ov_data = ov.json()
    assert ov_data["total_transactions"] >= 40
    assert ov_data["total_transaction_value"] > 0

    trends = client.get("/api/v1/analytics/trends", headers=viewer)
    assert trends.status_code == 200
    assert len(trends.json()) >= 1
    assert "rolling_avg_volume" in trends.json()[0]

    dist = client.get("/api/v1/analytics/distribution", headers=viewer)
    assert dist.status_code == 200
    assert len(dist.json()["by_type"]) >= 1
    assert len(dist.json()["by_country"]) >= 1
    assert len(dist.json()["by_risk_segment"]) >= 1

    merchants = client.get("/api/v1/analytics/merchants", headers=viewer)
    assert merchants.status_code == 200
    assert len(merchants.json()) >= 1
    assert merchants.json()[0]["rank"] == 1

    # Audit logs: viewer forbidden, admin allowed
    assert client.get("/api/v1/audit", headers=viewer).status_code == 403
    audit = client.get("/api/v1/audit", headers=admin)
    assert audit.status_code == 200
    assert audit.json()["total"] >= 1
