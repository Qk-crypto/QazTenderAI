from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional, List


_PRICE_RE = re.compile(r"(?P<amount>\d{1,3}(?:[\s,]\d{3})*(?:[\.,]\d{1,2})?|\d+(?:[\.,]\d{1,2})?)\s*(?P<cur>EUR|USD|KZT|RUB|₸|€|\$)", re.IGNORECASE)
_QTY_RE = re.compile(r"(?:qty|quantity|кол-во|количество)\s*[:=]?\s*(?P<qty>\d+(?:[\.,]\d+)?)", re.IGNORECASE)
_UNIT_RE = re.compile(r"\b(pcs|piece|pieces|шт\.?|кг|kg|l|litre|литр)\b", re.IGNORECASE)


@dataclass(frozen=True)
class ExtractedItem:
    name: str
    quantity: Optional[float]
    unit: Optional[str]
    unit_price: Optional[float]
    currency: Optional[str]


def _parse_amount(s: str) -> float:
    s = s.strip().replace(" ", "").replace(",", "")
    s = s.replace("₸", "").replace("€", "").replace("$", "")
    s = s.replace(",", ".")
    try:
        return float(s)
    except Exception:
        return 0.0


def _norm_currency(cur: str) -> str:
    c = (cur or "").upper()
    if c == "₸":
        return "KZT"
    if c == "€":
        return "EUR"
    if c == "$":
        return "USD"
    return c


def extract_items_from_text(text: str, default_currency: str = "KZT") -> List[ExtractedItem]:
    t = text or ""
    lines = [ln.strip() for ln in t.split("\n") if ln.strip()]
    items: List[ExtractedItem] = []

    # heuristic: treat lines that contain a price as an item line
    for ln in lines:
        pm = _PRICE_RE.search(ln)
        if not pm:
            continue
        amount = _parse_amount(pm.group("amount"))
        cur = _norm_currency(pm.group("cur"))
        qm = _QTY_RE.search(ln)
        qty = float(qm.group("qty").replace(",", ".")) if qm else None
        um = _UNIT_RE.search(ln)
        unit = um.group(1) if um else None
        # naive name: text before price
        name = ln[: pm.start()].strip(" -:;,.") or "Item"
        items.append(ExtractedItem(name=name, quantity=qty, unit=unit, unit_price=amount, currency=cur or default_currency))

    if not items and lines:
        items.append(ExtractedItem(name=lines[0][:120] or "Item", quantity=None, unit=None, unit_price=None, currency=default_currency))
    return items
