from fastapi.testclient import TestClient

from app.models import UserRole
from tests.conftest import PASSWORD, login


def test_login_and_me(client: TestClient, make_user):
    make_user("Anna@Example.com".lower(), role=UserRole.ADMIN)

    headers = login(client, "  ANNA@example.com ")
    response = client.get("/api/auth/me", headers=headers)

    assert response.status_code == 200
    assert response.json()["email"] == "anna@example.com"
    assert response.json()["role"] == "admin"


def test_wrong_password_is_rejected(client: TestClient, make_user):
    make_user("anna@example.com")

    response = client.post(
        "/api/auth/login", data={"username": "anna@example.com", "password": "wrong-password"}
    )

    assert response.status_code == 401


def test_inactive_user_cannot_log_in(client: TestClient, make_user):
    make_user("gone@example.com", is_active=False)

    response = client.post(
        "/api/auth/login", data={"username": "gone@example.com", "password": PASSWORD}
    )

    assert response.status_code == 401


def test_endpoints_require_token(client: TestClient):
    assert client.get("/api/books").status_code == 401
    assert client.get("/api/books", headers={"Authorization": "Bearer junk"}).status_code == 401


def test_login_rate_limit(client: TestClient, make_user):
    make_user("anna@example.com")
    bad = {"username": "anna@example.com", "password": "wrong-password"}

    statuses = [client.post("/api/auth/login", data=bad).status_code for _ in range(5)]
    blocked = client.post("/api/auth/login", data={**bad, "password": PASSWORD})

    assert statuses == [401] * 5
    assert blocked.status_code == 429
    assert int(blocked.headers["Retry-After"]) > 0


def test_successful_login_resets_rate_limit(client: TestClient, make_user):
    make_user("anna@example.com")
    bad = {"username": "anna@example.com", "password": "wrong-password"}

    for _ in range(4):
        client.post("/api/auth/login", data=bad)
    login(client, "anna@example.com")
    statuses = [client.post("/api/auth/login", data=bad).status_code for _ in range(5)]

    assert statuses == [401] * 5


def test_login_works_when_redis_is_down(client: TestClient, make_user, redis):
    make_user("anna@example.com")
    redis.connected = False

    assert login(client, "anna@example.com")
