from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RuleSignals:
    has_brand_lock: int
    has_single_supplier_hint: int
    has_excessive_requirements: int
    mentions_warranty: int


def build_rule_signals(text: str) -> RuleSignals:
    t = (text or "")
    low = t.lower()
    brand_lock = 1 if ("no equivalent" in low or "без аналога" in low or "only brand" in low or "только" in low) else 0
    single_supplier = 1 if ("single supplier" in low or "sole supplier" in low or "direct award" in low) else 0
    excessive = 1 if ("iso " in low or "iso27001" in low or "fips" in low or "eal" in low) else 0
    warranty = 1 if ("warranty" in low or "гарант" in low) else 0
    return RuleSignals(brand_lock, single_supplier, excessive, warranty)
