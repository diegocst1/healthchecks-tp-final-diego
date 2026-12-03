import time
import uuid

import jwt
import pytest

from fastapi.testclient import TestClient

from app.main import app
from app.database import save_client, get_client
from app.security import hash_secret


SECRET = "jwt-secret-exclusivo-para-pruebas-123456"


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("JWT_SECRET", SECRET)
    monkeypatch.setenv(
        "AUTH_DB_PATH",
        str(tmp_path / "auth.sqlite3")
    )

    with TestClient(app) as c:
        save_client(
            "reader",
            hash_secret("reader-test"),
            "checks:read"
        )
        save_client(
            "editor",
            hash_secret("editor-test"),
            "checks:read checks:write"
        )
        save_client(
            "admin",
            hash_secret("admin-test"),
            "checks:read checks:write checks:delete ping:write"
        )
        yield c


def get_token(client, name="reader"):
    response = client.post(
        "/v2/auth/token",
        json={
            "client_id": name,
            "client_secret": f"{name}-test"
        }
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def headers(token, scope="checks:read"):
    return {
        "Authorization": f"Bearer {token}",
        "X-Required-Scope": scope
    }


def test_token_claims(client):
    token = get_token(client)
    payload = jwt.decode(
        token,
        SECRET,
        algorithms=["HS256"]
    )

    assert payload["sub"] == "reader"
    assert payload["scope"] == "checks:read"
    assert payload["exp"] - payload["iat"] == 900
    uuid.UUID(payload["jti"])


def test_secret_is_hashed(client):
    stored = get_client("reader")["secret_hash"]
    assert stored != "reader-test"
    assert stored.startswith("$2")


def test_invalid_credentials(client):
    response = client.post(
        "/v2/auth/token",
        json={
            "client_id": "reader",
            "client_secret": "incorrecto"
        }
    )
    assert response.status_code == 401


def test_missing_token(client):
    response = client.get("/internal/validate")
    assert response.status_code == 401
    assert response.json()["detail"] == "invalid_token"
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_valid_token(client):
    token = get_token(client)
    response = client.get(
        "/internal/validate",
        headers=headers(token)
    )
    assert response.status_code == 204


def test_expired_token(client):
    now = int(time.time())

    token = jwt.encode({
        "sub": "reader",
        "scope": "checks:read",
        "iat": now - 1000,
        "exp": now - 100,
        "jti": str(uuid.uuid4())
    }, SECRET, algorithm="HS256")

    assert client.get(
        "/internal/validate",
        headers=headers(token)
    ).status_code == 401


def test_modified_payload(client):
    token = get_token(client)
    parts = token.split(".")

    parts[1] = (
        ("A" if parts[1][0] != "A" else "B")
        + parts[1][1:]
    )

    modified = ".".join(parts)

    assert client.get(
        "/internal/validate",
        headers=headers(modified)
    ).status_code == 401


def test_unsigned_token(client):
    original = get_token(client)

    payload = jwt.decode(
        original,
        SECRET,
        algorithms=["HS256"]
    )

    token = jwt.encode(
        payload,
        key="",
        algorithm="none"
    )

    assert client.get(
        "/internal/validate",
        headers=headers(token)
    ).status_code == 401


@pytest.mark.parametrize(
    "name,scope,expected",
    [
        ("reader", "checks:read", 204),
        ("reader", "checks:write", 403),
        ("editor", "checks:write", 204),
        ("editor", "checks:delete", 403),
        ("admin", "checks:delete", 204),
        ("admin", "ping:write", 204),
    ]
)
def test_scopes(client, name, scope, expected):
    token = get_token(client, name)

    response = client.get(
        "/internal/validate",
        headers=headers(token, scope)
    )

    assert response.status_code == expected


def test_revocation(client):
    token = get_token(client)

    payload = jwt.decode(
        token,
        SECRET,
        algorithms=["HS256"]
    )

    start = time.monotonic()

    response = client.post(
        "/v2/auth/revoke",
        headers=headers(token),
        json={"jti": payload["jti"]}
    )

    assert response.status_code == 200

    response = client.get(
        "/internal/validate",
        headers=headers(token)
    )

    assert response.status_code == 401
    assert time.monotonic() - start <= 5


def test_metrics(client):
    get_token(client)

    response = client.get("/metrics")

    assert response.status_code == 200
    assert "auth_requests_total" in response.text
    assert "auth_tokens_issued_total" in response.text


def test_health(client):
    assert client.get("/healthz").status_code == 200
    assert client.get("/readyz").status_code == 200
