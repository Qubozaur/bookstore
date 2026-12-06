from fastapi.testclient import TestClient

from tests.conftest import PASSWORD, login


def test_admin_creates_seller_who_can_log_in(client: TestClient, admin_headers):
    response = client.post(
        "/api/users",
        json={"email": "New@Example.com", "full_name": "New Seller", "password": PASSWORD},
        headers=admin_headers,
    )

    assert response.status_code == 201
    assert response.json()["role"] == "seller"
    assert login(client, "new@example.com")


def test_duplicate_email_conflicts(client: TestClient, admin_headers):
    payload = {"email": "admin@example.com", "full_name": "Again", "password": PASSWORD}

    assert client.post("/api/users", json=payload, headers=admin_headers).status_code == 409


def test_seller_cannot_manage_users(client: TestClient, seller_headers):
    assert client.get("/api/users", headers=seller_headers).status_code == 403


def test_deactivated_user_loses_access(client: TestClient, admin_headers, make_user):
    seller = make_user("bob@example.com")
    bob_headers = login(client, "bob@example.com")

    response = client.patch(
        f"/api/users/{seller.id}", json={"is_active": False}, headers=admin_headers
    )

    assert response.status_code == 200
    assert client.get("/api/auth/me", headers=bob_headers).status_code == 401


def test_admin_cannot_deactivate_self(client: TestClient, admin_headers):
    me = client.get("/api/auth/me", headers=admin_headers).json()

    response = client.patch(
        f"/api/users/{me['id']}", json={"role": "seller"}, headers=admin_headers
    )

    assert response.status_code == 422
