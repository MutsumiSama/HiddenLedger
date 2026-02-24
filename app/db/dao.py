from __future__ import annotations

from datetime import datetime
from typing import Iterable

from app.db.database import get_connection
from app.models.transaction import Transaction


def insert_transaction(
    ts: str,
    type_: str,
    amount_cents: int,
    category: str,
    note: str,
) -> int:
    created_at = datetime.utcnow().isoformat(timespec="seconds")
    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO transactions (ts, type, amount_cents, category, note, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (ts, type_, amount_cents, category, note, created_at),
        )
        conn.commit()
        return int(cur.lastrowid)


def list_transactions() -> Iterable[Transaction]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, ts, type, amount_cents, category, note, created_at
            FROM transactions
            ORDER BY ts DESC, id DESC
            """
        ).fetchall()
    return [
        Transaction(
            id=row["id"],
            ts=row["ts"],
            type=row["type"],
            amount_cents=row["amount_cents"],
            category=row["category"],
            note=row["note"],
            created_at=row["created_at"],
        )
        for row in rows
    ]


def delete_transaction(tx_id: int) -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM transactions WHERE id = ?", (tx_id,))
        conn.commit()


def list_transactions_in_range(start_date: str, end_date: str) -> Iterable[Transaction]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, ts, type, amount_cents, category, note, created_at
            FROM transactions
            WHERE ts >= ? AND ts < ?
            ORDER BY ts DESC, id DESC
            """,
            (start_date, end_date),
        ).fetchall()
    return [
        Transaction(
            id=row["id"],
            ts=row["ts"],
            type=row["type"],
            amount_cents=row["amount_cents"],
            category=row["category"],
            note=row["note"],
            created_at=row["created_at"],
        )
        for row in rows
    ]


def get_monthly_totals(start_date: str, end_date: str) -> tuple[int, int]:
    with get_connection() as conn:
        income = conn.execute(
            """
            SELECT COALESCE(SUM(amount_cents), 0)
            FROM transactions
            WHERE type = '收入' AND ts >= ? AND ts < ?
            """,
            (start_date, end_date),
        ).fetchone()[0]
        expense = conn.execute(
            """
            SELECT COALESCE(SUM(amount_cents), 0)
            FROM transactions
            WHERE type = '支出' AND ts >= ? AND ts < ?
            """,
            (start_date, end_date),
        ).fetchone()[0]
    return int(income), int(expense)


def get_monthly_top_expense_categories(
    start_date: str,
    end_date: str,
    limit: int = 3,
) -> list[tuple[str, int]]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT category, SUM(amount_cents) AS total
            FROM transactions
            WHERE type = '支出' AND ts >= ? AND ts < ?
            GROUP BY category
            ORDER BY total DESC
            LIMIT ?
            """,
            (start_date, end_date, limit),
        ).fetchall()
    return [(row["category"], int(row["total"])) for row in rows]

