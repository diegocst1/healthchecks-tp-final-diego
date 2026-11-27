import hmac
import os

from fastapi import HTTPException, Request

from app.database import get_conn, put_conn


def get_project(request: Request):
    api_key = request.headers.get("X-Api-Key", "")
    if len(api_key) != 32:
        raise HTTPException(status_code=401, detail="missing api key")

    lookup_key = api_key
    if api_key.startswith("hcw_"):
        secret = os.getenv("HEALTHCHECKS_SECRET_KEY")
        if not secret:
            raise HTTPException(
                status_code=503, detail="Healthchecks API key validation not configured"
            )
        digest = hmac.digest(secret.encode(), api_key.encode(), "sha256")
        lookup_key = f"{api_key[4:12]}.{digest.hex()}"

    conn = get_conn()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT id FROM accounts_project WHERE api_key = %s",
                (lookup_key,),
            )
            row = cursor.fetchone()
    finally:
        put_conn(conn)

    if row is None:
        raise HTTPException(status_code=401, detail="wrong api key")
    return row[0]
