from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional


class InputMode(str, Enum):
    TEXT = "text"
    URL = "url"
    FILE = "file"


@dataclass(frozen=True)
class AcquiredDocument:
    mode: InputMode
    source: str
    raw_text: str
    content_type: str = "text/plain"
    url_final: Optional[str] = None


@dataclass(frozen=True)
class CanonicalDocument:
    canonical_text: str
    canonical_text_hash: str
    content_type: str = "text/plain"
    url_final: Optional[str] = None
