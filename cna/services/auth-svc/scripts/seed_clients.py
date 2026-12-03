import os

from app.database import init_db, save_client
from app.security import hash_secret

clients = [
    (
        "reader",
        os.environ["AUTH_READER_SECRET"],
        "checks:read"
    ),
    (
        "editor",
        os.environ["AUTH_EDITOR_SECRET"],
        "checks:read checks:write"
    ),
    (
        "admin",
        os.environ["AUTH_ADMIN_SECRET"],
        "checks:read checks:write checks:delete ping:write"
    )
]

init_db()

for client_id, secret, scope in clients:
    save_client(
        client_id,
        hash_secret(secret),
        scope
    )

    print(f"Cliente configurado: {client_id} | {scope}")
