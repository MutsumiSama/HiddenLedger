from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Transaction:
    id: int
    ts: str
    type: str
    amount_cents: int
    category: str
    note: str
    created_at: str


