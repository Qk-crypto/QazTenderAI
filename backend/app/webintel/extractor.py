from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional


_PRICE_PATTERNS = [
    re.compile(r"(€|EUR)\s*(\d{1,3}(?:[\s,]\d{3})*(?:[\.,]\d{1,2})?)", re.IGNORECASE),
    re.compile(r"(\d{1,3}(?:[\s,]\d{3})*(?:[\.,]\d{1,2})?)\s*(€|EUR)", re.IGNORECASE),
    re.compile(r"(\$|USD)\s*(\d{1,3}(?:[\s,]\d{3})*(?:[\.,]\d{1,2})?)", re.IGNORECASE),
    re.compile(r"(\d{1,3}(?:[\s,]\d{3})*(?:[\.,]\d{1,2})?)\s*(\$|USD)", re.IGNORECASE),
]


@dataclass(frozen=True)
class PriceResult:
    amount: float
    currency: str
    raw: str


def _to_float(s: str) -> float:
    s = s.strip().replace(" ", "").replace(",", "")
    s = s.replace(",", ".")
    try:
        return float(s)
    except Exception:
        return 0.0


def extract_first_price(text: str) -> Optional[PriceResult]:
    t = text or ""
    for pat in _PRICE_PATTERNS:
        m = pat.search(t)
        if not m:
            continue
        g1, g2 = m.group(1), m.group(2)
        if g1 in ("€", "EUR", "$", "USD"):
            cur = "EUR" if "€" in g1 or "EUR" in g1.upper() else "USD"
            amt = _to_float(g2)
        else:
            cur = "EUR" if "€" in g2 or "EUR" in g2.upper() else "USD"
            amt = _to_float(g1)
        if amt > 0:
            return PriceResult(amount=amt, currency=cur, raw=m.group(0))
    return None
