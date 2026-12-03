import os
import time
import uuid

import bcrypt
import jwt

from app.database import is_revoked

ALGORITHM = "HS256"
TOKEN_DURATION = 900


def signing_key():
    key = os.environ["JWT_SECRET"]

    if len(key.encode()) < 32:
        raise RuntimeError("JWT_SECRET requiere al menos 32 bytes")

    return key


def hash_secret(secret):
    return bcrypt.hashpw(
        secret.encode(),
        bcrypt.gensalt()
    ).decode()


def verify_secret(secret, secret_hash):
    try:
        return bcrypt.checkpw(
            secret.encode(),
            secret_hash.encode()
        )
    except ValueError:
        return False


def issue_token(client_id, scope):
    now = int(time.time())

    payload = {
        "sub": client_id,
        "scope": scope,
        "iat": now,
        "exp": now + TOKEN_DURATION,
        "jti": str(uuid.uuid4())
    }

    return jwt.encode(
        payload,
        signing_key(),
        algorithm=ALGORITHM
    )


def validate_token(token):
    payload = jwt.decode(
        token,
        signing_key(),
        algorithms=[ALGORITHM],
        options={
            "require": ["sub", "scope", "iat", "exp", "jti"]
        }
    )

    if not isinstance(payload["scope"], str):
        raise jwt.InvalidTokenError("Scope invalido")

    if is_revoked(payload["jti"]):
        raise jwt.InvalidTokenError("Token revocado")

    return payload
