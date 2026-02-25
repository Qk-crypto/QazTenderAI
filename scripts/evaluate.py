from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from sklearn.metrics import classification_report, mean_absolute_error

from backend.app.ml.model import load_bundle, predict


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="backend/app/ml/artifacts/qaztender_eu_baseline.joblib")
    ap.add_argument("--data", default="backend/app/ml/demo_eu_weaklabels.jsonl")
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    bundle = load_bundle(args.model)
    examples = load_jsonl(Path(args.data))
    if args.limit and len(examples) > args.limit:
        examples = examples[: args.limit]

    y_spec = []
    y_lowc = []
    y_over = []
    p_spec = []
    p_lowc = []
    p_over = []

    for ex in examples:
        txt = str(ex.get("canonical_text") or "")
        labels = ex.get("labels") or {}
        y_spec.append(int(labels.get("label_spec_manipulation", 0) > 0))
        y_lowc.append(int(labels.get("label_low_competition", 0) > 0))
        y_over.append(float(labels.get("weak_overall_risk", 0.0)) / 100.0)

        out = predict(bundle, txt)
        p_spec.append(float(out.spec_manipulation))
        p_lowc.append(float(out.price_inflation))  # proxy head
        p_over.append(float(out.overall_risk))

    y_spec = np.asarray(y_spec, dtype=int)
    y_lowc = np.asarray(y_lowc, dtype=int)
    y_over = np.asarray(y_over, dtype=float)

    spec_pred = (np.asarray(p_spec) >= 0.5).astype(int)
    lowc_pred = (np.asarray(p_lowc) >= 0.5).astype(int)

    print("=== Spec manipulation (binary) ===")
    print(classification_report(y_spec, spec_pred, zero_division=0))

    print("=== Low competition (proxy binary) ===")
    print(classification_report(y_lowc, lowc_pred, zero_division=0))

    print("=== Overall risk (regression, 0..1) ===")
    print(f"MAE: {mean_absolute_error(y_over, np.asarray(p_over)):.4f}")
    print(f"Mean pred: {float(np.mean(p_over)):.4f} | Mean true: {float(np.mean(y_over)):.4f}")


if __name__ == "__main__":
    main()
