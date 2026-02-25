from __future__ import annotations

from dataclasses import dataclass
import re


@dataclass(frozen=True)
class QueryPlan:
    normalized_name: str
    queries: list[str]


def build_queries(item_name: str) -> QueryPlan:
    name = (item_name or "").strip()
    name = re.sub(r"\s+", " ", name)
    norm = name.lower()
    queries = [
        f"{name} price",
        f"buy {name} price",
        f"{name} EUR price",
    ]
    return QueryPlan(normalized_name=norm, queries=queries)
