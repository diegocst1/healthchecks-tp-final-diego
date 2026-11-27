
import asyncio
import logging
import os
import sqlite3
import smtplib

import aio_pika
from pydantic import ValidationError

from app.schemas import CheckDownEvent
from app.notifiers.webhook import send_webhook
from app.delivery_store import record_delivery
from app.notifiers.email import send_email

logger = logging.getLogger(__name__)

QUEUE_NAME = "healthchecks.alerts"
DLQ_NAME = "healthchecks.alerts.dlq"


async def process_message(message: aio_pika.IncomingMessage):
    try:
        event = CheckDownEvent.model_validate_json(message.body)
    except ValidationError as exc:
        logger.warning(
            "Evento inválido enviado a DLQ: %s",
            exc,
        )
        await message.reject(requeue=False)
        return

    logger.info(
        "Alerta recibida: check_id=%s, nombre=%s, estado=%s",
        event.payload.check_id,
        event.payload.check_name,
        event.payload.new_status,
    )

    try:
        await send_webhook(
            "POST",
            os.environ["ALERT_WEBHOOK_URL"],
            headers={"Content-Type": "application/json"},
            body=event.model_dump_json(),
        )
    except Exception:
        logger.exception("Falló el webhook; evento enviado a la cola de fallidos")
        await message.reject(requeue=False)
        return

    try:
        await asyncio.to_thread(record_delivery, event)
    except (OSError, sqlite3.Error):
        logger.exception("El webhook se entregó, pero falló el registro en la base")
        await message.reject(requeue=False)
        return
    recipient = os.getenv("ALERTS_EMAIL_TO")
    if recipient:
        try:
            await asyncio.to_thread(send_email, event, recipient)
        except (OSError, smtplib.SMTPException):
            logger.exception("Falló el envío por correo")
            await message.reject(requeue=False)
            return
        logger.info("Correo entregado: %s", event.type)
    await message.ack()
    logger.info("Webhook entregado: %s", event.type)


async def consume_alerts():
    connection = await aio_pika.connect_robust(
        host="127.0.0.1",
        port=5672,
        login="alerts",
        password=os.environ["RABBITMQ_PASSWORD"],
    )

    async with connection:
        channel = await connection.channel()
        await channel.set_qos(prefetch_count=1)

        await channel.declare_queue(
            DLQ_NAME,
            durable=True,
        )

        queue = await channel.declare_queue(
            QUEUE_NAME,
            durable=True,
            arguments={
                "x-dead-letter-exchange": "",
                "x-dead-letter-routing-key": DLQ_NAME,
            },
        )

        logger.info("Esperando eventos en %s", QUEUE_NAME)

        await queue.consume(process_message)
        await asyncio.Future()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    try:
        asyncio.run(consume_alerts())
    except KeyboardInterrupt:
        logger.info("Consumidor detenido")
