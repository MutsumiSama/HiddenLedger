from __future__ import annotations

from app.db import dao
from app.db.database import init_db


def test_insert_and_list(tmp_path, monkeypatch):
    db_path = tmp_path / "test.sqlite3"
    monkeypatch.setenv("LEDGER_DB_PATH", str(db_path))
    init_db()

    tx_id = dao.insert_transaction(
        ts="2026-02-24",
        type_=" ’»Î",
        amount_cents=12345,
        category="≤‚ ‘",
        note="µ•≤‚",
    )

    rows = list(dao.list_transactions())
    assert len(rows) == 1
    assert rows[0].id == tx_id
    assert rows[0].amount_cents == 12345
