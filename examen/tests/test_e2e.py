import base64
import json
import subprocess
import time
import uuid

import httpx
import jwt
import pytest


BASE = "https://localhost:9443"
SECRET = "examen-ci-signing-key-only-for-tests-2026"
API_KEY = "0123456789abcdef0123456789abcdef"

COMPOSE = [
    "docker", "compose",
    "-p", "examen-ci",
    "-f", "examen/compose.yaml"
]


@pytest.fixture
def client():
    with httpx.Client(
        base_url=BASE,
        verify=False,
        timeout=10
    ) as c:
        yield c


def get_token(client, name="reader"):
    r = client.post(
        "/v2/auth/token",
        json={
            "client_id": name,
            "client_secret": f"{name}-test"
        }
    )

    assert r.status_code == 200, r.text
    return r.json()["access_token"]


def headers(token=None):
    result = {"X-Api-Key": API_KEY}

    if token:
        result["Authorization"] = f"Bearer {token}"

    return result


def assert_unauthorized(response):
    assert response.status_code == 401, response.text
    assert response.json()["detail"] == "invalid_token"
    assert "Bearer" in response.headers["WWW-Authenticate"]


def test_t1_valid_and_missing_token(client):
    token = get_token(client)

    payload = jwt.decode(
        token, SECRET, algorithms=["HS256"]
    )

    assert payload["sub"] == "reader"
    assert payload["scope"] == "checks:read"
    assert payload["exp"] - payload["iat"] == 900
    uuid.UUID(payload["jti"])

    r = client.get(
        "/v2/checks/",
        headers=headers(token)
    )

    assert r.status_code == 200, r.text
    assert isinstance(r.json()["checks"], list)

    r = client.get(
        "/v2/checks/",
        headers=headers()
    )

    assert_unauthorized(r)


def test_t2_invalid_tokens(client):
    original = get_token(client)

    payload = jwt.decode(
        original, SECRET, algorithms=["HS256"]
    )

    now = int(time.time())

    expired = jwt.encode(
        {
            **payload,
            "iat": now - 1000,
            "exp": now - 100
        },
        SECRET,
        algorithm="HS256"
    )

    parts = original.split(".")

    altered = {
        **payload,
        "scope": "checks:read checks:write"
    }

    parts[1] = base64.urlsafe_b64encode(
        json.dumps(altered).encode()
    ).decode().rstrip("=")

    modified = ".".join(parts)

    unsigned = jwt.encode(
        payload,
        key="",
        algorithm="none"
    )

    for name, token in [
        ("expired", expired),
        ("modified", modified),
        ("unsigned", unsigned)
    ]:
        r = client.get(
            "/v2/checks/",
            headers=headers(token)
        )

        assert_unauthorized(r)
        print(f"{name}: HTTP {r.status_code}")


def test_t3_auth_service_failure(client):
    token = get_token(client)

    assert client.get(
        "/v2/checks/",
        headers=headers(token)
    ).status_code == 200

    subprocess.run(
        COMPOSE + ["stop", "auth-svc"],
        check=True
    )

    try:
        for path in [
            "/v2/checks/",
            "/api/v3/checks/",
            "/v2/ping/22222222-2222-4222-8222-222222222222",
            "/v2/unknown"
        ]:
            r = client.get(
                path,
                headers=headers(token)
            )

            assert r.status_code == 503, r.text
            assert r.json()["detail"] == \
                "auth_service_unavailable"

            print(f"{path}: HTTP {r.status_code}")

        r = client.get("/accounts/login/")

        assert r.status_code == 200
        print("Monolito: HTTP 200")

    finally:
        subprocess.run(
            COMPOSE + ["start", "auth-svc"],
            check=True
        )

        deadline = time.monotonic() + 30

        while time.monotonic() < deadline:
            try:
                r = client.get(
                    "/v2/checks/",
                    headers=headers(token)
                )

                if r.status_code == 200:
                    break
            except httpx.HTTPError:
                pass

            time.sleep(1)
        else:
            pytest.fail("auth-svc no se recupero")


def test_t4_scopes_and_revocation(client):
    reader = get_token(client, "reader")
    editor = get_token(client, "editor")
    admin = get_token(client, "admin")

    r = client.post(
        "/v2/checks/",
        headers=headers(reader),
        json={"name": "Prueba T4"}
    )

    assert r.status_code == 403
    assert r.json()["detail"] == "insufficient_scope"

    r = client.post(
        "/v2/checks/",
        headers=headers(editor),
        json={"name": "Prueba T4"}
    )

    assert r.status_code == 201

    r = client.get(
        "/v2/ping/22222222-2222-4222-8222-222222222222",
        headers=headers(admin)
    )

    assert r.status_code == 200

    payload = jwt.decode(
        reader, SECRET, algorithms=["HS256"]
    )

    start = time.monotonic()

    r = client.post(
        "/v2/auth/revoke",
        headers=headers(reader),
        json={"jti": payload["jti"]}
    )

    assert r.status_code == 200

    r = client.get(
        "/v2/checks/",
        headers=headers(reader)
    )

    assert_unauthorized(r)

    elapsed = time.monotonic() - start

    assert elapsed <= 5

    print(f"Revocacion efectiva en {elapsed:.3f}s")


def test_json_logs(client):
    token = get_token(client)

    payload = jwt.decode(
        token, SECRET, algorithms=["HS256"]
    )

    r = client.get(
        "/v2/checks/",
        headers=headers(token)
    )

    assert r.status_code == 200

    logs = subprocess.check_output(
        COMPOSE + [
            "logs",
            "--no-color",
            "--no-log-prefix",
            "auth-svc"
        ],
        text=True
    )

    events = []

    for line in logs.splitlines():
        try:
            event = json.loads(line)

            if isinstance(event, dict):
                events.append(event)

        except json.JSONDecodeError:
            continue

    matching = [
        event for event in events
        if event.get("client_id") == "reader"
        and event.get("jti") == payload["jti"]
    ]

    assert len(matching) >= 2, \
        "No se encontraron los logs JSON esperados"

    assert token not in logs, \
        "El JWT completo no debe aparecer en los logs"

    assert "reader-test" not in logs, \
        "El secreto del cliente no debe aparecer en los logs"

    print("Logs JSON verificados correctamente")
    print("client_id:", payload["sub"])
    print("jti:", payload["jti"])


def query_db(sql):
    return subprocess.check_output(
        COMPOSE + [
            "exec", "-T", "postgres",
            "psql",
            "-U", "healthchecks",
            "-d", "healthchecks",
            "-t", "-A",
            "-v", "ON_ERROR_STOP=1",
            "-c", sql
        ],
        text=True
    ).strip()


def test_database_persistence(client):
    reader = get_token(client, "reader")
    editor = get_token(client, "editor")
    admin = get_token(client, "admin")

    check_code = "22222222-2222-4222-8222-222222222222"

    checks_before = int(query_db(
        "SELECT COUNT(*) FROM api_check"
    ))

    pings_before = int(query_db(
        "SELECT COUNT(*) FROM api_ping"
    ))

    # Reader no puede crear checks.
    r = client.post(
        "/v2/checks/",
        headers=headers(reader),
        json={"name": "No debe crearse"}
    )

    assert r.status_code == 403

    assert int(query_db(
        "SELECT COUNT(*) FROM api_check"
    )) == checks_before

    # Editor puede crear checks.
    r = client.post(
        "/v2/checks/",
        headers=headers(editor),
        json={"name": "Persistencia CI"}
    )

    assert r.status_code == 201, r.text

    assert int(query_db(
        "SELECT COUNT(*) FROM api_check"
    )) == checks_before + 1

    # Reader no puede enviar pings.
    r = client.get(
        f"/v2/ping/{check_code}",
        headers=headers(reader)
    )

    assert r.status_code == 403

    assert int(query_db(
        "SELECT COUNT(*) FROM api_ping"
    )) == pings_before

    # Admin puede enviar pings.
    r = client.get(
        f"/v2/ping/{check_code}",
        headers=headers(admin)
    )

    assert r.status_code == 200, r.text

    assert int(query_db(
        "SELECT COUNT(*) FROM api_ping"
    )) == pings_before + 1

    assert query_db(
        "SELECT status FROM api_check "
        f"WHERE code = '{check_code}'"
    ) == "up"

    print("Persistencia PostgreSQL verificada")
    print("Operaciones no autorizadas sin cambios")
    print("Operaciones autorizadas persistidas")


@pytest.mark.parametrize(
    "method,path",
    [
        ("GET", "/v2/checks/"),
        ("POST", "/v2/checks/"),
        ("GET", "/v2/checks/22222222-2222-4222-8222-222222222222"),
        ("PUT", "/v2/checks/22222222-2222-4222-8222-222222222222"),
        ("DELETE", "/v2/checks/22222222-2222-4222-8222-222222222222"),
        ("GET", "/v2/ping/22222222-2222-4222-8222-222222222222"),
        ("POST", "/v2/ping/22222222-2222-4222-8222-222222222222"),
        ("GET", "/api/v3/checks/"),
        ("POST", "/api/v3/checks/"),
        ("GET", "/ping/22222222-2222-4222-8222-222222222222"),
        ("POST", "/v2/auth/revoke"),
        ("GET", "/v2/unknown"),
    ]
)
def test_protected_routes(client, method, path):
    r = client.request(
        method,
        path,
        headers=headers(),
        json={} if method in ("POST", "PUT") else None
    )

    assert_unauthorized(r)

    print(f"{method} {path}: HTTP {r.status_code}")


@pytest.mark.parametrize(
    "path",
    [
        "/v2",
        "/v2/checks",
        "/v2/ping",
        "/api/v3/checks",
        "/ping",
    ]
)
def test_routes_without_trailing_slash(client, path):
    r = client.get(path, headers=headers())

    assert_unauthorized(r)
    assert r.headers.get_list("www-authenticate") == ["Bearer"]


def test_http_requires_tls():
    script = """
import urllib.request
import urllib.error
import json

for path in [
    "/v2/checks/",
    "/v2/auth/token",
    "/api/v3/checks/",
    "/ping/test",
]:
    try:
        urllib.request.urlopen("http://gateway" + path)
        raise AssertionError("HTTP permitido: " + path)
    except urllib.error.HTTPError as e:
        assert e.code == 426
        assert json.loads(e.read()) == {
            "detail": "https_required"
        }

with urllib.request.urlopen("http://gateway/") as r:
    assert r.status == 200
"""

    subprocess.run(
        COMPOSE + [
            "exec", "-T", "auth-svc",
            "python", "-c", script
        ],
        check=True
    )
