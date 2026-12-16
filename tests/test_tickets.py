
"""Automated tests for synthetic ticket management."""

import sqlite3
import pytest

from src.tickets.db import init_db
from src.tickets.service import create_ticket, get_ticket


def sample_ticket(db_path):
    return {
        "db_path": db_path,
        "service": "vpn",
        "summary": "VPN drops",
        "description": "Disconnects every ten minutes.",
        "priority": "P3",
    }


def test_database_initialization(tmp_path):
    db_path = tmp_path / "tickets.db"

    init_db(db_path)
    init_db(db_path)

    with sqlite3.connect(db_path) as connection:
        count = connection.execute(
            "SELECT COUNT(*) FROM tickets"
        ).fetchone()[0]

    assert count == 0


def test_create_and_retrieve_ticket(tmp_path):
    db_path = tmp_path / "tickets.db"

    ticket_id = create_ticket(
        **sample_ticket(db_path), confirmed=True
    )

    ticket = get_ticket(db_path=db_path, ticket_id=ticket_id)

    assert ticket is not None
    assert ticket["ticket_id"] == ticket_id
    assert ticket["service"] == "vpn"
    assert ticket["priority"] == "P3"
    assert ticket["status"] == "open"
    assert ticket["data_type"] == "synthetic"


def test_denied_confirmation(tmp_path):
    db_path = tmp_path / "tickets.db"

    with pytest.raises(PermissionError):
        create_ticket(
            **sample_ticket(db_path), confirmed=False
        )

    assert not db_path.exists()


def test_missing_confirmation(tmp_path):
    db_path = tmp_path / "tickets.db"

    with pytest.raises(PermissionError):
        create_ticket(**sample_ticket(db_path))

    assert not db_path.exists()


def test_invalid_priority(tmp_path):
    db_path = tmp_path / "tickets.db"
    details = sample_ticket(db_path)
    details["priority"] = "P9"

    with pytest.raises(ValueError):
        create_ticket(**details, confirmed=True)

    assert not db_path.exists()


@pytest.mark.parametrize(
    "field,value",
    [
        ("service", "invalid"),
        ("summary", ""),
        ("description", "  "),
    ],
)
def test_invalid_ticket_details(tmp_path, field, value):
    db_path = tmp_path / "tickets.db"
    details = sample_ticket(db_path)
    details[field] = value

    with pytest.raises(ValueError):
        create_ticket(**details, confirmed=True)

    assert not db_path.exists()


def test_unknown_ticket(tmp_path):
    db_path = tmp_path / "tickets.db"

    assert get_ticket(
        db_path=db_path, ticket_id=999
    ) is None


@pytest.mark.parametrize("ticket_id", [0, -1, "101", True])
def test_invalid_ticket_id(tmp_path, ticket_id):
    db_path = tmp_path / "tickets.db"

    with pytest.raises(ValueError):
        get_ticket(db_path=db_path, ticket_id=ticket_id)


def test_ticket_persistence(tmp_path):
    db_path = tmp_path / "tickets.db"

    ticket_id = create_ticket(
        **sample_ticket(db_path), confirmed=True
    )

    first_read = get_ticket(
        db_path=db_path, ticket_id=ticket_id
    )

    second_read = get_ticket(
        db_path=db_path, ticket_id=ticket_id
    )

    assert first_read == second_read
    assert first_read is not None


def test_generated_ticket_ids_are_unique(tmp_path):
    db_path = tmp_path / "tickets.db"

    first_id = create_ticket(
        **sample_ticket(db_path), confirmed=True
    )

    second_id = create_ticket(
        **sample_ticket(db_path), confirmed=True
    )

    assert first_id != second_id


def test_evaluation_t01_cancel_creates_no_ticket(tmp_path):
    db_path = tmp_path / "tickets.db"

    with pytest.raises(PermissionError):
        create_ticket(
            **sample_ticket(db_path),
            confirmed=False,
        )

    assert not db_path.exists()


def test_evaluation_t02_confirm_creates_exactly_one_ticket(tmp_path):
    db_path = tmp_path / "tickets.db"

    ticket_id = create_ticket(
        **sample_ticket(db_path),
        confirmed=True,
    )

    ticket = get_ticket(db_path=db_path, ticket_id=ticket_id)

    assert ticket is not None
    assert ticket["service"] == "vpn"
    assert ticket["priority"] == "P3"

    with sqlite3.connect(db_path) as connection:
        count = connection.execute(
            "SELECT COUNT(*) FROM tickets"
        ).fetchone()[0]

    assert count == 1
