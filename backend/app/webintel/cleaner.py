from __future__ import annotations

import math
from dataclasses import dataclass
from typing import List


@dataclass(frozen=True)
class Aggregated:
    low: float
    avg: float
    high: float
    confidence: float
    values: List[float]


def aggregate(values: List[float], n_sources: int) -> Aggregated:
    vals = [float(v) for v in values if v is not None and float(v) > 0]
    if not vals:
        return Aggregated(low=0.0, avg=0.0, high=0.0, confidence=0.0, values=[])

    vals.sort()
    avg = sum(vals) / len(vals)
    # robust-ish: clip extremes for CI
    def pct(p):
        i = int(round((p / 100.0) * (len(vals) - 1)))
        return vals[max(0, min(len(vals) - 1, i))]

    low = pct(10)
    high = pct(90)

    # confidence heuristic: more sources and tighter spread -> higher
    spread = (high - low) / max(1e-9, avg)
    conf = 0.15 + 0.12 * min(6, n_sources)
    conf *= max(0.25, min(1.0, 1.2 - spread))
    conf = max(0.05, min(0.85, conf))

    return Aggregated(low=float(low), avg=float(avg), high=float(high), confidence=float(conf), values=vals)
