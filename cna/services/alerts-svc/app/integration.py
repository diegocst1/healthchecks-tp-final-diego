import os
import secrets
from datetime import datetime, timezone
from typing import Annotated, Literal
from uuid import UUID, uuid4

import aio_pika
from fastapi import Header, HTTPException

from app.consumer import QUEUE_NAME
from app.main import app
from app.schemas import CheckDownEvent, CheckPayload


@app.post("/healthchecks/{status}", status_code=202)
async def receive_alert(
    status: Literal["up", "down"],
    check_id: UUID,
    check_name: str,
    authorization: Annotated[str | None, Header()] = None,
):
    token = os.environ["HEALTHCHECKS_WEBHOOK_TOKEN"]
    if not secrets.compare_digest(
        (authorization or "").encode(), f"Bearer {token}".encode()
    ):
        raise HTTPException(401, "Token inválido")

    event_id = uuid4()
    event = CheckDownEvent(
        event_id=event_id,
        type=f"healthchecks.check.{status}",
        version="1.0",
        occurred_at=datetime.now(timezone.utc),
        request_id=event_id,
        payload=CheckPayload(
            check_id=check_id,
            check_name=check_name,
            old_status="unknown",
            new_status=status,
            reason="healthchecks_webhook",
        ),
    )

    try:
        async with await aio_pika.connect(
            host="127.0.0.1",
            login="alerts",
            password=os.environ["RABBITMQ_PASSWORD"],
            timeout=5,
        ) as connection:
            channel = await connection.channel(on_return_raises=True)
            await channel.default_exchange.publish(
                aio_pika.Message(
                    body=event.model_dump_json().encode(),
                    content_type="application/json",
                    delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
                ),
                routing_key=QUEUE_NAME,
                mandatory=True,
                timeout=5,
            )
    except (aio_pika.exceptions.AMQPException, OSError, TimeoutError):
        raise HTTPException(503, "No se pudo publicar en RabbitMQ") from None

    return {"event_id": event_id}
