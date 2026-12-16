"""Ticket management operations for synthetic CeylonTech data."""

import sqlite3
from contextlib import closing
from pathlib import Path

from .db import init_db
from .priority import validate_priority


VALID_SERVICES = frozenset({
    "vpn", "email", "browser", "printer",
    "office", "network", "other"
})


def create_ticket(
    *,
    db_path: str | Path,
    service: str,
    summary: str,
    description: str,
    priority: str,
    confirmed: bool = False,
) -> int:
    """Create a synthetic ticket only after explicit confirmation."""

    if confirmed is not True:
        raise PermissionError(
            "Ticket creation requires explicit confirmation."
        )

    if not isinstance(service, str) or service not in VALID_SERVICES:
        raise ValueError("Invalid ticket service.")

    if not isinstance(summary, str) or not summary.strip():
        raise ValueError("Ticket summary cannot be empty.")

    if not isinstance(description, str) or not description.strip():
        raise ValueError("Ticket description cannot be empty.")

    validated_priority = validate_priority(priority)

    init_db(db_path)

    with closing(sqlite3.connect(db_path)) as connection:
        with connection:
            cursor = connection.execute(
                """
                INSERT INTO tickets
                    (service, summary, description, priority)
                VALUES (?, ?, ?, ?)
                """,
                (
                    service,
                    summary.strip(),
                    description.strip(),
                    validated_priority,
                ),
            )
            ticket_id = cursor.lastrowid

    if ticket_id is None:
        raise RuntimeError("Ticket creation did not return an ID.")

    return ticket_id


def get_ticket(
    *,
    db_path: str | Path,
    ticket_id: int,
) -> dict | None:
    """Retrieve a synthetic ticket by ID, or return None."""

    if type(ticket_id) is not int or ticket_id < 1:
        raise ValueError("Ticket ID must be a positive integer.")

    init_db(db_path)

    with closing(sqlite3.connect(db_path)) as connection:
        connection.row_factory = sqlite3.Row

        row = connection.execute(
            """
            SELECT ticket_id, service, summary, description,
                   priority, status, created_at, data_type
            FROM tickets
            WHERE ticket_id = ?
            """,
            (ticket_id,),
        ).fetchone()

    return dict(row) if row is not None else None
