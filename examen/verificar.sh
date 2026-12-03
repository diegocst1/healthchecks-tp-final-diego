#!/usr/bin/env bash

set -uo pipefail

cd "$(dirname "$0")/.."

mkdir -p resultados

rm -f resultados/unitarias.xml \
      resultados/e2e.xml \
      resultados/verificacion.json

status=0

trap 'make examen-down' EXIT

echo "=== Pruebas unitarias y de contrato ==="
make examen-test || status=1

echo "=== Pruebas E2E ==="
make examen-e2e || status=1

echo "=== Verificacion de requisitos ==="
python3 examen/generar_resultados.py || status=1

exit "$status"
