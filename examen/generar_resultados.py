import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

root = Path("resultados")
root.mkdir(exist_ok=True)

tests = {}

for filename in ("unitarias.xml", "e2e.xml"):
    path = root / filename

    if not path.exists():
        continue

    for case in ET.parse(path).iter("testcase"):
        name = case.attrib["name"]

        passed = all(
            case.find(tag) is None
            for tag in ("failure", "error", "skipped")
        )

        tests[name] = passed

requirements = {
    "R1": [
        "test_token_claims",
        "test_secret_is_hashed",
        "test_invalid_credentials"
    ],
    "R2": [
        "test_missing_token",
        "test_valid_token",
        "test_expired_token",
        "test_modified_payload",
        "test_unsigned_token",
        "test_t1_valid_and_missing_token",
        "test_t2_invalid_tokens",
        "test_http_requires_tls",
        "test_routes_without_trailing_slash[/v2]",
        "test_routes_without_trailing_slash[/v2/checks]",
        "test_routes_without_trailing_slash[/v2/ping]",
        "test_routes_without_trailing_slash[/api/v3/checks]",
        "test_routes_without_trailing_slash[/ping]"
    ],
    "R3": [
        "test_t3_auth_service_failure"
    ],
    "R4": [
        "test_revocation",
        "test_t4_scopes_and_revocation",
        "test_database_persistence",
        "test_scopes[reader-checks:read-204]",
        "test_scopes[reader-checks:write-403]",
        "test_scopes[editor-checks:write-204]",
        "test_scopes[editor-checks:delete-403]",
        "test_scopes[admin-checks:delete-204]",
        "test_scopes[admin-ping:write-204]"
    ],
    "R5": [
        "test_metrics",
        "test_json_logs"
    ]
}

results = []

for requirement, expected in requirements.items():
    missing = [
        name for name in expected
        if not tests.get(name, False)
    ]

    passed = not missing

    results.append({
        "id": requirement,
        "resultado": "pasa" if passed else "falla",
        "detalle": (
            "Pruebas automatizadas aprobadas"
            if passed
            else "Pruebas faltantes o fallidas: " + ", ".join(missing)
        )
    })

    print(
        requirement,
        "PASS" if passed else "FAIL"
    )

output = root / "verificacion.json"

output.write_text(
    json.dumps(results, indent=2, ensure_ascii=False) + "\n",
    encoding="utf-8"
)

print(f"Reporte generado: {output}")

sys.exit(0 if all(
    r["resultado"] == "pasa"
    for r in results
) else 1)
