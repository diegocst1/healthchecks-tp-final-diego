import json
import logging

from datetime import datetime, timezone
from prometheus_client import Counter

logger = logging.getLogger("auth-svc")
logger.setLevel(logging.INFO)

handler = logging.StreamHandler()
handler.setFormatter(logging.Formatter("%(message)s"))
logger.addHandler(handler)
logger.propagate = False

AUTH_REQUESTS = Counter(
    "auth_requests_total",
    "Authentication and authorization decisions",
    ["result"]
)

TOKENS_ISSUED = Counter(
    "auth_tokens_issued_total",
    "JWT tokens issued"
)


def decision(result, client_id=None, jti=None):
    AUTH_REQUESTS.labels(result=result).inc()

    logger.info(json.dumps({
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "service": "auth-svc",
        "result": result,
        "client_id": client_id,
        "jti": jti
    }))
