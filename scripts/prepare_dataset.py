from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from backend.app.ingestion.canonicalize import canonicalize_and_hash


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="backend/app/ml/eu_dataset_builder/qaztender_eu_weaklabels_sample.csv")
    ap.add_argument("--output", default="backend/app/ml/demo_eu_weaklabels.jsonl")
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    inp = Path(args.input)
    if not inp.exists():
        raise SystemExit(f"Input not found: {inp}")

    outp = Path(args.output)
    outp.parent.mkdir(parents=True, exist_ok=True)

    lines = []
    with inp.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            tender_id = r.get("tender_id") or r.get("id") or r.get("notice_id") or ""
            text = (r.get("text") or r.get("spec_text") or "").strip()
            if not text:
                title = (r.get("title") or "").strip()
                desc = (r.get("description") or r.get("body") or "").strip()
                text = (title + "\n" + desc).strip()
            if not text:
                continue
            canonical_text, canonical_text_hash = canonicalize_and_hash(text)
            labels = {
                "label_spec_manipulation": int(float(r.get("label_spec_manipulation", "0") or 0)),
                "label_low_competition": int(float(r.get("label_low_competition", "0") or 0)),
                "weak_overall_risk": float(r.get("weak_overall_risk", "0") or 0.0),
            }
            lines.append(json.dumps({"tender_id": tender_id, "canonical_text": canonical_text, "canonical_text_hash": canonical_text_hash, "labels": labels}, ensure_ascii=False))
            if args.limit and len(lines) >= args.limit:
                break

    if not lines:
        raise SystemExit("No usable rows produced.")

    outp.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {len(lines)} rows to {outp}")


if __name__ == "__main__":
    main()
