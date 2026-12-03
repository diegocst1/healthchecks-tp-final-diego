from contextlib import asynccontextmanager

import jwt

from fastapi import FastAPI, Header, HTTPException, Response
from pydantic import BaseModel
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST

from app.database import init_db, get_client, revoke_token

from app.security import (
    signing_key,
    issue_token,
    validate_token,
    verify_secret,
    TOKEN_DURATION
)

from app.observability import decision, TOKENS_ISSUED


@asynccontextmanager
async def lifespan(app):
    signing_key()
    init_db()
    yield


app = FastAPI(
    title="Healthchecks Auth Service",
    version="1.0.0",
    lifespan=lifespan
)


class Credentials(BaseModel):
    client_id: str
    client_secret: str


class RevokeRequest(BaseModel):
    jti: str


def unauthorized():
    return HTTPException(
        status_code=401,
        detail="invalid_token",
        headers={"WWW-Authenticate": "Bearer"}
    )


def authenticate(authorization):
    if not authorization or not authorization.startswith("Bearer "):
        decision("unauthorized")
        raise unauthorized()

    try:
        return validate_token(authorization[7:])
    except jwt.InvalidTokenError:
        decision("unauthorized")
        raise unauthorized()


@app.get("/healthz")
def healthz():
    return {"status": "alive"}


@app.get("/readyz")
def readyz():
    init_db()
    return {"status": "ready"}


@app.get("/metrics")
def metrics():
    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST
    )


@app.post("/v2/auth/token")
def token(credentials: Credentials):
    client = get_client(credentials.client_id)

    if not client or not verify_secret(
        credentials.client_secret,
        client["secret_hash"]
    ):
        decision("invalid_credentials", credentials.client_id)
        raise unauthorized()

    access_token = issue_token(
        client["client_id"],
        client["scope"]
    )

    payload = validate_token(access_token)

    TOKENS_ISSUED.inc()

    decision(
        "issued",
        client["client_id"],
        payload["jti"]
    )

    return {
        "access_token": access_token,
        "token_type": "Bearer",
        "expires_in": TOKEN_DURATION,
        "scope": client["scope"]
    }


@app.get("/internal/validate")
def validate(
    authorization: str | None = Header(default=None),
    x_required_scope: str | None = Header(default=None)
):
    payload = authenticate(authorization)

    if (
        x_required_scope
        and x_required_scope not in payload["scope"].split()
    ):
        decision(
            "forbidden",
            payload["sub"],
            payload["jti"]
        )

        raise HTTPException(
            status_code=403,
            detail="insufficient_scope"
        )

    decision(
        "authorized",
        payload["sub"],
        payload["jti"]
    )

    return Response(status_code=204)


@app.post("/v2/auth/revoke")
def revoke(
    body: RevokeRequest,
    authorization: str | None = Header(default=None)
):
    payload = authenticate(authorization)

    if body.jti != payload["jti"]:
        decision(
            "forbidden",
            payload["sub"],
            payload["jti"]
        )

        raise HTTPException(
            status_code=403,
            detail="cannot_revoke_other_token"
        )

    revoke_token(
        payload["jti"],
        payload["sub"],
        payload["exp"]
    )

    decision(
        "revoked",
        payload["sub"],
        payload["jti"]
    )

    return {"status": "revoked"}
