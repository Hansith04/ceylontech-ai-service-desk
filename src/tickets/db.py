"""SQLite database foundation for synthetic support tickets."""

import sqlite3
from contextlib import closing
from pathlib import Path


SCHEMA = """
CREATE TABLE IF NOT EXISTS tickets (
    ticket_id INTEGER PRIMARY KEY,

    service TEXT NOT NULL CHECK (
        service IN (
            'vpn', 'email', 'browser', 'printer',
            'office', 'network', 'other'
        )
    ),

    summary TEXT NOT NULL CHECK (trim(summary) <> ''),

    description TEXT NOT NULL CHECK (trim(description) <> ''),

    priority TEXT NOT NULL CHECK (
        priority IN ('P1', 'P2', 'P3', 'P4')
    ),

    status TEXT NOT NULL DEFAULT 'open'
        CHECK (trim(status) <> ''),

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    data_type TEXT NOT NULL DEFAULT 'synthetic'
        CHECK (data_type = 'synthetic')
) STRICT;
"""


def init_db(db_path: str | Path) -> None:
    """Initialize the ticket database without deleting existing tickets."""

    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with closing(sqlite3.connect(path)) as connection:
        with connection:
            connection.execute(SCHEMA)
