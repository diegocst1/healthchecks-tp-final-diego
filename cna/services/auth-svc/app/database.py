import os
import sqlite3

from contextlib import contextmanager
from pathlib import Path


@contextmanager
def connection():
    path = Path(os.getenv("AUTH_DB_PATH", "data/auth.sqlite3"))
    path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(path, timeout=5)
    conn.row_factory = sqlite3.Row

    try:
        with conn:
            yield conn
    finally:
        conn.close()


def init_db():
    with connection() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS clients (
                client_id TEXT PRIMARY KEY,
                secret_hash TEXT NOT NULL,
                scope TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS revoked_tokens (
                jti TEXT PRIMARY KEY,
                client_id TEXT NOT NULL,
                expires_at INTEGER NOT NULL
            );
        """)


def get_client(client_id):
    with connection() as conn:
        return conn.execute(
            "SELECT * FROM clients WHERE client_id = ?",
            (client_id,)
        ).fetchone()


def save_client(client_id, secret_hash, scope):
    with connection() as conn:
        conn.execute("""
            INSERT INTO clients (client_id, secret_hash, scope)
            VALUES (?, ?, ?)
            ON CONFLICT(client_id) DO UPDATE SET
                secret_hash = excluded.secret_hash,
                scope = excluded.scope
        """, (client_id, secret_hash, scope))


def is_revoked(jti):
    with connection() as conn:
        return conn.execute(
            "SELECT 1 FROM revoked_tokens WHERE jti = ?",
            (jti,)
        ).fetchone() is not None


def revoke_token(jti, client_id, expires_at):
    with connection() as conn:
        conn.execute("""
            INSERT OR IGNORE INTO revoked_tokens
                (jti, client_id, expires_at)
            VALUES (?, ?, ?)
        """, (jti, client_id, expires_at))
