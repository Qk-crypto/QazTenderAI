from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Optional, Tuple

from .model import load_bundle, save_bundle, train_baseline, predict, TrainedModelBundle
from .schema import ModelOutputs, ModelMeta

ARTIFACT_PATH = os.getenv("QAZTENDER_MODEL_PATH", "backend/app/ml/artifacts/qaztender_eu_baseline.joblib")
DEMO_EU_JSONL = os.getenv("QAZTENDER_EU_DEMO_DATA", "backend/app/ml/demo_eu_weaklabels.jsonl")


class ModelNotReady(RuntimeError):
    pass


_bundle: Optional[TrainedModelBundle] = None


def load_jsonl(path: str) -> list[dict]:
    p = Path(path)
    if not p.exists():
        return []
    out: list[dict] = []
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        out.append(json.loads(line))
    return out


def ensure_model_ready() -> TrainedModelBundle:
    global _bundle
    if _bundle is not None:
        return _bundle

    artifact = Path(ARTIFACT_PATH)
    if artifact.exists():
        _bundle = load_bundle(str(artifact))
        return _bundle

    examples = load_jsonl(DEMO_EU_JSONL)
    if len(examples) < 20:
        raise ModelNotReady("Model artifact not found and demo EU dataset missing/too small.")

    bundle = train_baseline(examples, model_version="1.0.0")
    save_bundle(bundle, str(artifact))
    _bundle = bundle
    return _bundle


def infer(canonical_text: str) -> Tuple[ModelOutputs, ModelMeta]:
    bundle = ensure_model_ready()
    outputs = predict(bundle, canonical_text)
    return outputs, bundle.meta
