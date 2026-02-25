from __future__ import annotations

import hashlib
import os
import time
from dataclasses import dataclass
from typing import Optional

from .query_builder import build_queries
from .fetcher import SearchHit, fetch_page_text, search_duckduckgo
from .extractor import extract_first_price
from .cleaner import aggregate
from .storage import WebCache


# Bump this whenever you change caching logic / want to invalidate old cache.
_CACHE_VERSION = "v3"


@dataclass(frozen=True)
class PriceEvidence:
    url: str
    domain: str
    title: str
    snippet: str
    extracted_price: float
    currency: str
    timestamp: float
    raw_text: str


@dataclass(frozen=True)
class MarketIntel:
    item_name: str
    normalized_name: str
    market_low: float
    market_avg: float
    market_high: float
    confidence: float
    samples: list[float]
    evidence: list[PriceEvidence]
    mode: str  # "live" | "cache" | "demo"


def _key_for_item(name: str, target_currency: str) -> str:
    """
    Include currency + version to prevent poisoning and to invalidate old cache immediately.
    """
    base = f"{_CACHE_VERSION}::{name.strip().lower()}::{(target_currency or '').upper()}"
    h = hashlib.sha256(base.encode("utf-8")).hexdigest()
    return f"market:{h}"


def fetch_market_intel(
    item_name: str,
    target_currency: str = "EUR",
    max_sources: int = 10,
    cache_ttl_s: int = 6 * 3600,
    cache: Optional[WebCache] = None,
) -> MarketIntel:
    cache = cache or WebCache()
    plan = build_queries(item_name)
    cache_key = _key_for_item(plan.normalized_name, target_currency=target_currency)

    # Safe defaults: never reuse cached demo-without-evidence
    cached = cache.get(cache_key, ttl_s=cache_ttl_s)
    if cached:
        payload = cached.payload or {}
        cached_evidence = payload.get("evidence", []) or []
        cached_samples = payload.get("samples", []) or []
        cached_mode = str(payload.get("mode") or "cache").lower()

        # If cache has no evidence and says demo-ish, ignore it and go live search
        if cached_mode == "demo" and not cached_evidence:
            cached = None
        elif cached_evidence or cached_samples:
            return MarketIntel(
                item_name=item_name,
                normalized_name=str(payload.get("normalized_name") or plan.normalized_name),
                market_low=float(payload.get("market_low") or 0.0),
                market_avg=float(payload.get("market_avg") or 0.0),
                market_high=float(payload.get("market_high") or 0.0),
                confidence=float(payload.get("confidence") or 0.05),
                samples=[float(x) for x in cached_samples],
                evidence=[PriceEvidence(**e) for e in cached_evidence],
                mode="cache",
            )

    hits: list[SearchHit] = []
    for q in plan.queries:
        try:
            hits.extend(search_duckduckgo(q, max_hits=max_sources))
        except Exception:
            continue

    seen = set()
    uniq: list[SearchHit] = []
    for h in hits:
        u = (h.url or "").strip()
        if not u or u in seen:
            continue
        seen.add(u)
        uniq.append(h)
        if len(uniq) >= max_sources:
            break

    evidence: list[PriceEvidence] = []
    samples: list[float] = []

    fx_to_eur = {"EUR": 1.0, "USD": 0.92, "KZT": 1.0 / 520.0, "RUB": 1.0 / 95.0}

    def convert(amount: float, cur: str, to_cur: str) -> tuple[float, float]:
        cur = (cur or "").upper()
        to_cur = (to_cur or "").upper()
        if cur == to_cur:
            return float(amount), 0.0
        if cur not in fx_to_eur or to_cur not in fx_to_eur:
            return float(amount), 0.35
        eur = float(amount) * fx_to_eur[cur]
        out = eur / fx_to_eur[to_cur]
        return float(out), 0.20

    conf_penalty = 0.0

    # reduce junk
    def _bad_url(url: str) -> bool:
        u = (url or "").lower()
        if u.endswith(".pdf"):
            return True
        if any(x in u for x in ["/login", "/signin", "accounts.google.com", "facebook.com", "vk.com"]):
            return True
        return False

    for h in uniq:
        if _bad_url(h.url):
            continue
        try:
            page_text = fetch_page_text(h.url)
        except Exception:
            page_text = ""

        pr = None
        if page_text:
            try:
                pr = extract_first_price(page_text)
            except Exception:
                pr = None

        # fallback: snippet/title
        if not pr:
            fallback = "\n".join([h.title or "", h.snippet or ""]).strip()
            if fallback:
                try:
                    pr = extract_first_price(fallback)
                except Exception:
                    pr = None

        if not pr:
            continue

        try:
            converted, penalty = convert(float(pr.amount), pr.currency, target_currency)
            conf_penalty = max(conf_penalty, penalty)
            evidence.append(
                PriceEvidence(
                    url=h.url,
                    domain=h.domain,
                    title=h.title,
                    snippet=h.snippet,
                    extracted_price=float(converted),
                    currency=target_currency,
                    timestamp=float(time.time()),
                    raw_text=pr.raw,
                )
            )
            samples.append(float(converted))
        except Exception:
            continue

    cleaned = aggregate(samples, n_sources=len(evidence))

    if not cleaned.values:
        # deterministic fallback distribution (non-empty) with low confidence
        seed = int(hashlib.sha256(plan.normalized_name.encode("utf-8")).hexdigest()[:8], 16)
        rng = __import__("random").Random(seed)
        base = 900.0
        synth = [base * (0.75 + 0.55 * rng.random()) for _ in range(90)]
        cleaned = aggregate(synth, n_sources=0)

    mode = "live" if evidence else "demo"

    result = MarketIntel(
        item_name=item_name,
        normalized_name=plan.normalized_name,
        market_low=float(cleaned.low),
        market_avg=float(cleaned.avg),
        market_high=float(cleaned.high),
        confidence=max(0.05, float(cleaned.confidence) - conf_penalty),
        samples=[float(x) for x in cleaned.values],
        evidence=evidence,
        mode=mode,
    )

    # Cache only if we have real evidence (prevents locking demo into cache forever)
    if evidence:
        cache.set(
            cache_key,
            {
                "normalized_name": result.normalized_name,
                "market_low": result.market_low,
                "market_avg": result.market_avg,
                "market_high": result.market_high,
                "confidence": result.confidence,
                "samples": result.samples,
                "evidence": [e.__dict__ for e in result.evidence],
                "mode": result.mode,
            },
        )

    return result