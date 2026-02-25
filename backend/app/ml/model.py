from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

import joblib
import numpy as np
import scipy.sparse as sp
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression, Ridge

from .schema import ModelMeta, ModelOutputs
from .feature_builder import build_rule_signals

_SEED = 1337


class NumericFeatureExtractor(BaseEstimator, TransformerMixin):
    def fit(self, X, y=None):
        return self

    def transform(self, X):
        feats = []
        for txt in X:
            t = (txt or "")
            low = t.lower()
            rules = build_rule_signals(t)
            n_chars = len(t)
            n_lines = t.count("\n") + 1
            n_digits = sum(ch.isdigit() for ch in t)
            has_no_equiv = 1 if ("no equivalent" in low or "без аналога" in low) else 0
            feats.append(
                [
                    float(rules.has_brand_lock),
                    float(rules.has_single_supplier_hint),
                    float(rules.has_excessive_requirements),
                    float(rules.mentions_warranty),
                    float(has_no_equiv),
                    float(min(1.0, n_chars / 20000.0)),
                    float(min(1.0, n_lines / 400.0)),
                    float(min(1.0, n_digits / 2000.0)),
                ]
            )
        return sp.csr_matrix(np.asarray(feats, dtype=float))


@dataclass
class TrainedModelBundle:
    vectorizer: Any
    numeric: Any
    clf_spec: Any
    clf_lowcomp: Any
    reg_overall: Any
    calibrator: Optional[Any]
    meta: ModelMeta


def _build_text_vectorizer() -> TfidfVectorizer:
    return TfidfVectorizer(lowercase=True, strip_accents="unicode", ngram_range=(1, 2), max_features=50000, min_df=1)


def _featurize(bundle: TrainedModelBundle, texts: list[str]):
    X_text = bundle.vectorizer.transform(texts)
    X_num = bundle.numeric.transform(texts)
    return sp.hstack([X_text, X_num]).tocsr()


def train_baseline(examples: list[dict], model_name: str = "qaztender-eu-weaklabels-tfidf-ridge-lr", model_version: str = "1.0.0") -> TrainedModelBundle:
    if not examples:
        raise ValueError("No training examples provided.")

    texts = [str(ex.get("canonical_text") or "") for ex in examples]
    y_spec = np.asarray([int((ex.get("labels") or {}).get("label_spec_manipulation", 0) > 0) for ex in examples], dtype=int)
    y_lowc = np.asarray([int((ex.get("labels") or {}).get("label_low_competition", 0) > 0) for ex in examples], dtype=int)
    y_over = np.asarray([float((ex.get("labels") or {}).get("weak_overall_risk", 0.0)) for ex in examples], dtype=float)
    y_over = np.clip(y_over / 100.0, 0.0, 1.0)

    rng = np.random.default_rng(_SEED)
    idx = np.arange(len(texts))
    rng.shuffle(idx)

    n_valid = max(50, int(round(0.15 * len(texts)))) if len(texts) >= 400 else max(2, int(round(0.15 * len(texts))))
    valid_idx = idx[:n_valid]
    train_idx = idx[n_valid:] if len(idx) > n_valid else idx

    texts_train = [texts[i] for i in train_idx]
    texts_valid = [texts[i] for i in valid_idx]

    vectorizer = _build_text_vectorizer()
    numeric = NumericFeatureExtractor()

    X_train = sp.hstack([vectorizer.fit_transform(texts_train), numeric.fit_transform(texts_train)]).tocsr()

    clf_spec = LogisticRegression(solver="liblinear", random_state=_SEED, max_iter=2000)
    clf_lowc = LogisticRegression(solver="liblinear", random_state=_SEED + 1, max_iter=2000)
    reg_overall = Ridge(alpha=1.0, random_state=_SEED)

    clf_spec.fit(X_train, y_spec[train_idx])
    clf_lowc.fit(X_train, y_lowc[train_idx])
    reg_overall.fit(X_train, y_over[train_idx])

    calibrator = None
    calibrated_flag = False
    if len(texts_valid) >= 2:
        X_valid = sp.hstack([vectorizer.transform(texts_valid), numeric.transform(texts_valid)]).tocsr()
        raw = np.clip(reg_overall.predict(X_valid).astype(float), 0.0, 1.0)
        calibrator = IsotonicRegression(out_of_bounds="clip")
        calibrator.fit(raw, y_over[valid_idx])
        calibrated_flag = True

    meta = ModelMeta(model_name=model_name, model_version=model_version, trained_on_examples=int(len(examples)), calibrated=bool(calibrated_flag))
    return TrainedModelBundle(vectorizer, numeric, clf_spec, clf_lowc, reg_overall, calibrator, meta)


def predict(bundle: TrainedModelBundle, canonical_text: str) -> ModelOutputs:
    txt = canonical_text or ""
    X = _featurize(bundle, [txt])

    try:
        p_spec = float(bundle.clf_spec.predict_proba(X)[0, 1])
    except Exception:
        p_spec = 0.0
    try:
        p_lowc = float(bundle.clf_lowcomp.predict_proba(X)[0, 1])
    except Exception:
        p_lowc = 0.0

    raw_overall = float(bundle.reg_overall.predict(X)[0])
    raw_overall = float(np.clip(raw_overall, 0.0, 1.0))
    if bundle.calibrator is not None:
        try:
            raw_overall = float(bundle.calibrator.predict([raw_overall])[0])
        except Exception:
            pass
    overall = float(np.clip(raw_overall, 0.0, 1.0))

    rules = build_rule_signals(txt)
    digit_density = min(1.0, sum(ch.isdigit() for ch in txt) / 1200.0)
    price_inflation = float(np.clip(0.20 * p_spec + 0.10 * p_lowc + 0.15 * digit_density, 0.0, 1.0))
    quantity_anomaly = float(np.clip(0.10 * p_lowc + 0.12 * digit_density + 0.10 * rules.has_single_supplier_hint, 0.0, 1.0))

    return ModelOutputs(
        spec_manipulation=float(np.clip(p_spec, 0.0, 1.0)),
        price_inflation=float(np.clip(price_inflation, 0.0, 1.0)),
        quantity_anomaly=float(np.clip(quantity_anomaly, 0.0, 1.0)),
        overall_risk=overall,
    )


def save_bundle(bundle: TrainedModelBundle, path: str) -> None:
    Path(os.path.dirname(path)).mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {
            "vectorizer": bundle.vectorizer,
            "numeric": bundle.numeric,
            "clf_spec": bundle.clf_spec,
            "clf_lowcomp": bundle.clf_lowcomp,
            "reg_overall": bundle.reg_overall,
            "calibrator": bundle.calibrator,
            "meta": bundle.meta.__dict__,
        },
        path,
    )


def load_bundle(path: str) -> TrainedModelBundle:
    obj = joblib.load(path)
    meta = ModelMeta(**obj["meta"])
    return TrainedModelBundle(
        vectorizer=obj["vectorizer"],
        numeric=obj["numeric"],
        clf_spec=obj["clf_spec"],
        clf_lowcomp=obj["clf_lowcomp"],
        reg_overall=obj["reg_overall"],
        calibrator=obj.get("calibrator"),
        meta=meta,
    )
