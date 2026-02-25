from __future__ import annotations

import hashlib
import re
import unicodedata
from typing import Tuple


_WS_RE = re.compile(r"[ \t\f\v]+")


def canonicalize_text(text: str) -> str:
    t = text or ""
    # Normalize unicode, normalize newlines
    t = unicodedata.normalize("NFKC", t)
    t = t.replace("\r\n", "\n").replace("\r", "\n")
    # Strip BOM
    t = t.lstrip("\ufeff")
    # Collapse intra-line whitespace
    lines = []
    for ln in t.split("\n"):
        ln = _WS_RE.sub(" ", ln).strip()
        if ln:
            lines.append(ln)
    # Deterministic join
    return "\n".join(lines).strip()


def canonicalize_and_hash(text: str) -> Tuple[str, str]:
    canon = canonicalize_text(text)
    h = hashlib.sha256(canon.encode("utf-8")).hexdigest()
    return canon, h
