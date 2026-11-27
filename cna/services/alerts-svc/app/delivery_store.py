import os
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path


def record_delivery(event):
    database = Path(os.getenv("ALERTS_DB_PATH", "data/alerts.sqlite3"))
    database.parent.mkdir(parents=True, exist_ok=True)

    with closing(sqlite3.connect(database)) as connection, connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS deliveries (
                event_id TEXT PRIMARY KEY,
                check_name TEXT NOT NULL,
                status TEXT NOT NULL,
                delivered_at TEXT NOT NULL
            )
        """)
        connection.execute(
            """
            INSERT INTO deliveries (event_id, check_name, status, delivered_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(event_id) DO NOTHING
            """,
            (
                str(event.event_id),
                event.payload.check_name,
                event.payload.new_status,
                datetime.now(timezone.utc).isoformat(),
            ),
        )
