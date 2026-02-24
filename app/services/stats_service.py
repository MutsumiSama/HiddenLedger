from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from app.db import dao


@dataclass(frozen=True)
class MonthlyStats:
    year: int
    month: int
    income_cents: int
    expense_cents: int
    balance_cents: int
    top_expense: list[tuple[str, int, float]]


def _month_range(year: int, month: int) -> tuple[str, str]:
    start = date(year, month, 1)
    if month == 12:
        end = date(year + 1, 1, 1)
    else:
        end = date(year, month + 1, 1)
    return start.isoformat(), end.isoformat()


def get_monthly_stats(year: int, month: int) -> MonthlyStats:
    start_date, end_date = _month_range(year, month)
    income_cents, expense_cents = dao.get_monthly_totals(start_date, end_date)
    balance_cents = income_cents - expense_cents
    top_raw = dao.get_monthly_top_expense_categories(start_date, end_date, limit=3)

    top_expense: list[tuple[str, int, float]] = []
    for category, amount_cents in top_raw:
        ratio = amount_cents / expense_cents if expense_cents else 0.0
        top_expense.append((category, amount_cents, ratio))

    return MonthlyStats(
        year=year,
        month=month,
        income_cents=income_cents,
        expense_cents=expense_cents,
        balance_cents=balance_cents,
        top_expense=top_expense,
    )

