import os
import smtplib
from email.message import EmailMessage


def send_email(event, recipient: str) -> None:
    payload = event.payload
    status = payload.new_status.upper()

    message = EmailMessage()
    message["From"] = "alerts@example.test"
    message["To"] = recipient
    message["Subject"] = f"[Healthchecks] {payload.check_name}: {status}"
    message.set_content(
        f"Check: {payload.check_name}\n"
        f"Estado: {status}\n"
        f"Evento: {event.event_id}\n"
    )

    host = os.getenv("ALERTS_SMTP_HOST", "127.0.0.1")
    port = int(os.getenv("ALERTS_SMTP_PORT", "1025"))
    with smtplib.SMTP(host, port, timeout=5) as client:
        client.send_message(message)
