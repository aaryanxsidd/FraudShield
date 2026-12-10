from fastapi.testclient import TestClient

from tests.conftest import get_auth_headers


def test_health_endpoint(client: TestClient):
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "healthy"
    assert data["database"]["connected"] is True


def test_register_login_refresh_and_logout(client: TestClient):
    # Register defaults to viewer
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "newviewer@fraudshield.bank",
            "full_name": "New Viewer",
            "password": "StrongPassword!123",
        },
    )
    assert reg.status_code == 201, reg.text
    reg_data = reg.json()
    assert reg_data["user"]["role"]["name"] == "viewer"
    access_token = reg_data["access_token"]
    refresh_token = reg_data["refresh_token"]

    # Duplicate email fails with 409
    dup = client.post(
        "/api/v1/auth/register",
        json={
            "email": "newviewer@fraudshield.bank",
            "full_name": "Dup",
            "password": "StrongPassword!123",
        },
    )
    assert dup.status_code == 409

    # Refresh token rotation
    ref = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
    assert ref.status_code == 200
    new_refresh = ref.json()["refresh_token"]
    assert new_refresh != refresh_token

    # Old refresh token cannot be reused
    reuse = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
    assert reuse.status_code == 401

    # Me endpoint
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {access_token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "newviewer@fraudshield.bank"

    # Logout revokes new refresh token
    out = client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": new_refresh},
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert out.status_code == 200

    after_logout = client.post("/api/v1/auth/refresh", json={"refresh_token": new_refresh})
    assert after_logout.status_code == 401


def test_rbac_user_management(client: TestClient):
    viewer_headers = get_auth_headers(client, "viewer@fraudshield.bank")
    analyst_headers = get_auth_headers(client, "analyst@fraudshield.bank")
    admin_headers = get_auth_headers(client, "admin@fraudshield.bank")

    # Viewer cannot list or create users
    assert client.get("/api/v1/users", headers=viewer_headers).status_code == 403
    assert (
        client.post(
            "/api/v1/users",
            json={
                "email": "x@fraudshield.bank",
                "full_name": "X",
                "password": "Password123!",
                "role_name": "viewer",
            },
            headers=viewer_headers,
        ).status_code
        == 403
    )

    # Analyst can list users (for assignment) but cannot create/modify users
    assert client.get("/api/v1/users", headers=analyst_headers).status_code == 200
    assert (
        client.post(
            "/api/v1/users",
            json={
                "email": "x@fraudshield.bank",
                "full_name": "X",
                "password": "Password123!",
                "role_name": "viewer",
            },
            headers=analyst_headers,
        ).status_code
        == 403
    )

    # Admin can create and deactivate user
    created = client.post(
        "/api/v1/users",
        json={
            "email": "created@fraudshield.bank",
            "full_name": "Created Analyst",
            "password": "Password123!",
            "role_name": "fraud_analyst",
        },
        headers=admin_headers,
    )
    assert created.status_code == 201
    uid = created.json()["id"]

    updated = client.patch(
        f"/api/v1/users/{uid}",
        json={"is_active": False, "role_name": "viewer"},
        headers=admin_headers,
    )
    assert updated.status_code == 200
    assert updated.json()["is_active"] is False
    assert updated.json()["role"]["name"] == "viewer"

    # Deactivated user cannot login
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": "created@fraudshield.bank", "password": "Password123!"},
    )
    assert login_resp.status_code == 401
