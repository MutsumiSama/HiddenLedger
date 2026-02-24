from __future__ import annotations

from app.db import dao
from app.db.database import init_db
from app.services.stats_service import get_monthly_stats


def test_monthly_stats(tmp_path, monkeypatch):
    db_path = tmp_path / "stats.sqlite3"
    monkeypatch.setenv("LEDGER_DB_PATH", str(db_path))
    init_db()

    dao.insert_transaction("2026-02-01", "收入", 10000, "工资", "")
    dao.insert_transaction("2026-02-03", "支出", 3000, "餐饮", "")
    dao.insert_transaction("2026-02-05", "支出", 2000, "交通", "")
    dao.insert_transaction("2026-01-10", "支出", 5000, "教育", "")

    stats = get_monthly_stats(2026, 2)
    assert stats.income_cents == 10000
    assert stats.expense_cents == 5000
    assert stats.balance_cents == 5000
    assert len(stats.top_expense) == 2
    assert stats.top_expense[0][0] == "餐饮"


