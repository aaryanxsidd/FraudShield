from fastapi.testclient import TestClient

from tests.conftest import get_auth_headers


def test_ml_metrics_and_admin_retrain(client: TestClient):
    viewer = get_auth_headers(client, "viewer@fraudshield.bank")
    admin = get_auth_headers(client, "admin@fraudshield.bank")

    metrics_resp = client.get("/api/v1/ml/metrics", headers=viewer)
    assert metrics_resp.status_code == 200, metrics_resp.text
    data = metrics_resp.json()
    assert "synthetic" in data["disclaimer"].lower()
    m = data["active_model"]["metrics"]
    for key in ("accuracy", "precision", "recall", "f1_score", "roc_auc", "confusion_matrix", "precision_recall_curve"):
        assert key in m
    assert m["recall"] >= 0.75
    assert m["roc_auc"] >= 0.85

    # Viewer cannot retrain
    assert client.post("/api/v1/ml/train", headers=viewer).status_code == 403

    # Admin can retrain
    retrain = client.post("/api/v1/ml/train", headers=admin)
    assert retrain.status_code == 200
    models = client.get("/api/v1/ml/models", headers=admin).json()
    assert len(models) >= 2


def test_fraud_rules_configuration(client: TestClient):
    admin = get_auth_headers(client, "admin@fraudshield.bank")
    viewer = get_auth_headers(client, "viewer@fraudshield.bank")

    rules = client.get("/api/v1/fraud/rules", headers=viewer).json()
    assert len(rules) == 6
    rule_id = rules[0]["id"]

    # Viewer cannot update rules
    assert (
        client.patch(
            f"/api/v1/fraud/rules/{rule_id}",
            json={"threshold_value": 9999.0},
            headers=viewer,
        ).status_code
        == 403
    )

    # Admin updates rule
    upd = client.patch(
        f"/api/v1/fraud/rules/{rule_id}",
        json={"threshold_value": 7500.0, "is_enabled": True},
        headers=admin,
    )
    assert upd.status_code == 200
    assert upd.json()["threshold_value"] == 7500.0
