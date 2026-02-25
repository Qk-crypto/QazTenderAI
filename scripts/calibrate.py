from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from sklearn.isotonic import IsotonicRegression

from backend.app.ml.model import load_bundle, save_bundle, predict


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="backend/app/ml/artifacts/qaztender_eu_baseline.joblib")
    ap.add_argument("--data", default="backend/app/ml/demo_eu_weaklabels.jsonl")
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    model_path = Path(args.model)
    if not model_path.exists():
        raise SystemExit(f"Model not found: {model_path}")

    data = load_jsonl(Path(args.data))
    if not data:
        raise SystemExit("No calibration data.")

    bundle = load_bundle(str(model_path))

    y = []
    raw = []
    for ex in data:
        labels = ex.get("labels") or {}
        y.append(float(labels.get("weak_overall_risk", 0.0)) / 100.0)
        out = predict(bundle, str(ex.get("canonical_text") or ""))
        raw.append(float(out.overall_risk))

    y = np.clip(np.asarray(y, dtype=float), 0.0, 1.0)
    raw = np.clip(np.asarray(raw, dtype=float), 0.0, 1.0)

    iso = IsotonicRegression(out_of_bounds="clip")
    iso.fit(raw, y)
    bundle.calibrator = iso
    bundle.meta.calibrated = True

    out_path = Path(args.out) if args.out else model_path
    save_bundle(bundle, str(out_path))
    print(f"Saved calibrated model to {out_path}")


if __name__ == "__main__":
    main()
