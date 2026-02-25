from __future__ import annotations

import argparse
import json
from pathlib import Path

from backend.app.ml.model import train_baseline, save_bundle


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="backend/app/ml/demo_eu_weaklabels.jsonl")
    ap.add_argument("--out", default="backend/app/ml/artifacts/qaztender_eu_baseline.joblib")
    args = ap.parse_args()

    data_path = Path(args.data)
    if not data_path.exists():
        raise SystemExit(f"Dataset not found: {data_path}")

    examples = load_jsonl(data_path)
    if len(examples) < 20:
        raise SystemExit("Dataset too small (<20).")

    bundle = train_baseline(examples, model_version="1.0.0")
    save_bundle(bundle, str(Path(args.out)))
    print(f"Saved model artifact to {args.out}")


if __name__ == "__main__":
    main()
