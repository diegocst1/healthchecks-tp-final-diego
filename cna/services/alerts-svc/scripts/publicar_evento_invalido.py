import asyncio
import json
import os
from datetime import datetime, timezone
from uuid import uuid4

import aio_pika


async def main():
    event = {
        "event_id": str(uuid4()),
        "type": "healthchecks.check.down",
        "version": "1.0",
        "occurred_at": datetime.now(timezone.utc).isoformat(),
        "request_id": str(uuid4()),
        "payload": {
            "check_id": "NO_ES_UN_UUID",
            "check_name": "Demo",
            "old_status": "up",
            "new_status": "down",
            "reason": "timeout",
        },
    }

    connection = await aio_pika.connect_robust(
        host="127.0.0.1",
        port=5672,
        login="alerts",
        password=os.environ["RABBITMQ_PASSWORD"],
    )
    async with connection:
        channel = await connection.channel()
        await channel.default_exchange.publish(
            aio_pika.Message(
                body=json.dumps(event).encode(),
                content_type="application/json",
            ),
            routing_key="healthchecks.alerts",
        )


asyncio.run(main())
