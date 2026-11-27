#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

consultar_entregas() {
  python3 - <<'PY'
import sqlite3

with sqlite3.connect("file:data/alerts.sqlite3?mode=ro", uri=True) as db:
    for row in db.execute("""
        SELECT event_id, check_name, status, delivered_at
        FROM deliveries
        ORDER BY delivered_at, event_id
    """):
        print(*row, sep=" | ")
PY
}

antes=$(consultar_entregas)
if [[ -z "$antes" ]]; then
  echo "Generá al menos una entrega antes de verificar la persistencia."
  exit 1
fi

if [[ -z "${HEALTHCHECKS_WEBHOOK_TOKEN:-}" ]]; then
  read -rsp 'Pegá el token actual de Alerts Service, sin Bearer: ' HEALTHCHECKS_WEBHOOK_TOKEN
  printf '\n'
fi

sudo env \
  "HEALTHCHECKS_WEBHOOK_TOKEN=$HEALTHCHECKS_WEBHOOK_TOKEN" \
  "ALERTS_UID=$(id -u)" "ALERTS_GID=$(id -g)" \
  docker compose -f compose.yaml -f compose.alerts.yaml \
  up -d --no-deps --force-recreate alerts-worker

despues=$(consultar_entregas)
diff -u <(printf '%s\n' "$antes") <(printf '%s\n' "$despues")
echo "Historial conservado después de recrear el consumidor."
