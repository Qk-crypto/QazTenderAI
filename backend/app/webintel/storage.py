from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


_DEFAULT_CACHE_PATH = os.getenv("QAZTENDER_WEB_CACHE", "backend/app/data/web_cache.json")


@dataclass
class CacheEntry:
    ts: float
    payload: dict


class WebCache:
    def __init__(self, path: str = _DEFAULT_CACHE_PATH):
        self.path = path
        self._loaded = False
        self._db: dict[str, CacheEntry] = {}

    def _load(self) -> None:
        if self._loaded:
            return
        p = Path(self.path)
        if p.exists():
            try:
                raw = json.loads(p.read_text(encoding="utf-8"))
                for k, v in raw.items():
                    self._db[k] = CacheEntry(ts=float(v.get("ts", 0.0)), payload=dict(v.get("payload", {})))
            except Exception:
                self._db = {}
        self._loaded = True

    def _save(self) -> None:
        p = Path(self.path)
        p.parent.mkdir(parents=True, exist_ok=True)
        raw = {k: {"ts": e.ts, "payload": e.payload} for k, e in self._db.items()}
        p.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")

    def get(self, key: str, ttl_s: int) -> Optional[CacheEntry]:
        self._load()
        e = self._db.get(key)
        if not e:
            return None
        if time.time() - e.ts > ttl_s:
            return None
        return e

    def set(self, key: str, payload: dict) -> None:
        self._load()
        self._db[key] = CacheEntry(ts=time.time(), payload=payload)
        self._save()
