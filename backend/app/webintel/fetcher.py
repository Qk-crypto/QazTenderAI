from __future__ import annotations

import re
import time
from dataclasses import dataclass
from typing import List
from urllib.parse import quote_plus, urlparse

import requests
from bs4 import BeautifulSoup


@dataclass(frozen=True)
class SearchHit:
    url: str
    title: str
    snippet: str
    domain: str


def _domain(u: str) -> str:
    try:
        return urlparse(u).netloc.lower()
    except Exception:
        return ""


def search_duckduckgo(query: str, max_hits: int = 6, timeout_s: int = 15) -> List[SearchHit]:
    # HTML endpoint (no JS). Still can be blocked sometimes; caller must handle failure.
    q = quote_plus(query)
    url = f"https://duckduckgo.com/html/?q={q}"
    r = requests.get(url, timeout=timeout_s, headers={"User-Agent": "Mozilla/5.0 (QazTenderAI)"})
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "lxml")
    hits: List[SearchHit] = []
    for a in soup.select("a.result__a"):
        href = a.get("href") or ""
        title = a.get_text(" ", strip=True)
        container = a.find_parent(class_=re.compile(r"result"))
        snippet = ""
        if container:
            sn = container.select_one(".result__snippet")
            if sn:
                snippet = sn.get_text(" ", strip=True)
        if href.startswith("/l/?kh=") and "uddg=" in href:
            # decode duckduckgo redirect
            try:
                from urllib.parse import parse_qs, urlsplit, unquote

                qs = parse_qs(urlsplit(href).query)
                href = unquote(qs.get("uddg", [""])[0])
            except Exception:
                pass
        if href.startswith("http"):
            hits.append(SearchHit(url=href, title=title, snippet=snippet, domain=_domain(href)))
        if len(hits) >= max_hits:
            break
    return hits


def fetch_page_text(url: str, timeout_s: int = 15) -> str:
    r = requests.get(url, timeout=timeout_s, headers={"User-Agent": "Mozilla/5.0 (QazTenderAI)"})
    r.raise_for_status()
    ct = (r.headers.get("Content-Type") or "").lower()
    if "text/html" not in ct:
        # best-effort: treat as text
        try:
            return r.text
        except Exception:
            return ""
    soup = BeautifulSoup(r.text, "lxml")
    for tag in soup(["script", "style", "noscript"]):
        tag.extract()
    main = soup.find("main") or soup.find("article") or soup.body
    return (main.get_text("\n") if main else soup.get_text("\n")) or ""
