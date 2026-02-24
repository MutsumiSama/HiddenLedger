from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from app.db import dao

VALID_TYPES = {"收入", "支出"}


class ValidationError(ValueError):
    pass


def _parse_amount_cents(amount_text: str) -> int:
    if not amount_text.strip():
        raise ValidationError("金额不能为空")
    try:
        value = Decimal(amount_text)
    except InvalidOperation as exc:
        raise ValidationError("金额格式不正确") from exc
    if value <= 0:
        raise ValidationError("金额必须大于 0")
    cents = (value * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return int(cents)


def create_transaction(
    ts: str,
    type_: str,
    amount_text: str,
    category: str,
    note: str,
) -> int:
    if type_ not in VALID_TYPES:
        raise ValidationError("类型必须为收入或支出")
    if not ts:
        raise ValidationError("日期不能为空")
    amount_cents = _parse_amount_cents(amount_text)
    category = category.strip() or "未分类"
    note = note.strip()
    return dao.insert_transaction(ts, type_, amount_cents, category, note)


def get_transactions():
    return dao.list_transactions()


def get_transactions_for_month(year: int, month: int):
    start = date(year, month, 1)
    if month == 12:
        end = date(year + 1, 1, 1)
    else:
        end = date(year, month + 1, 1)
    return dao.list_transactions_in_range(start.isoformat(), end.isoformat())


def remove_transaction(tx_id: int) -> None:
    dao.delete_transaction(tx_id)


