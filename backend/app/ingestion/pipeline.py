from __future__ import annotations

from dataclasses import dataclass
from typing import List

from .types import AcquiredDocument, CanonicalDocument
from .canonicalize import canonicalize_and_hash


@dataclass(frozen=True)
class Chunk:
    idx: int
    text: str


@dataclass(frozen=True)
class SegmentedDocument:
    chunks: List[Chunk]


def to_canonical(acquired: AcquiredDocument) -> CanonicalDocument:
    canon, h = canonicalize_and_hash(acquired.raw_text)
    return CanonicalDocument(canonical_text=canon, canonical_text_hash=h, content_type=acquired.content_type, url_final=acquired.url_final)


def to_segmented(canonical: CanonicalDocument, max_chars: int = 1200) -> SegmentedDocument:
    txt = canonical.canonical_text or ""
    if not txt:
        return SegmentedDocument(chunks=[Chunk(idx=0, text="")])

    chunks: List[Chunk] = []
    cur = []
    cur_len = 0
    idx = 0
    for line in txt.split("\n"):
        if cur_len + len(line) + 1 > max_chars and cur:
            chunks.append(Chunk(idx=idx, text="\n".join(cur)))
            idx += 1
            cur = []
            cur_len = 0
        cur.append(line)
        cur_len += len(line) + 1
    if cur:
        chunks.append(Chunk(idx=idx, text="\n".join(cur)))
    return SegmentedDocument(chunks=chunks)
