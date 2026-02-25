from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ModelMeta:
    model_name: str
    model_version: str
    trained_on_examples: int
    calibrated: bool = False


@dataclass
class ModelOutputs:
    spec_manipulation: float
    price_inflation: float
    quantity_anomaly: float
    overall_risk: float
