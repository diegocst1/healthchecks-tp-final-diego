#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

mkdir -p tls

if [[ ! -f tls/server.crt || ! -f tls/server.key ]]; then
    openssl req -x509 -nodes -newkey rsa:2048 \
        -days 365 \
        -keyout tls/server.key \
        -out tls/server.crt \
        -subj "/CN=localhost" \
        -addext "subjectAltName=DNS:localhost,DNS:gateway,DNS:healthchecks.arqweb.test,IP:127.0.0.1"

    chmod 600 tls/server.key
fi

echo "Certificado TLS disponible"
