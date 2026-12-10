from pathlib import Path
from threading import Lock
from typing import Any

import joblib
import numpy as np

from app.ml.features.feature_engineer import FEATURE_COLUMNS


class FraudModelPredictor:
    """Thread-safe singleton loader & inference engine for persisted Joblib ML ensembles."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._loaded_path: str | None = None
        self._bundle: dict[str, Any] | None = None

    def load_bundle(self, artifact_path: str) -> dict[str, Any]:
        resolved = str(Path(artifact_path).resolve())
        with self._lock:
            if self._bundle is not None and self._loaded_path == resolved:
                return self._bundle
            bundle = joblib.load(resolved)
            self._bundle = bundle
            self._loaded_path = resolved
            return bundle

    def clear_cache(self) -> None:
        with self._lock:
            self._bundle = None
            self._loaded_path = None

    def predict(self, features: dict[str, float], artifact_path: str) -> dict[str, Any]:
        bundle = self.load_bundle(artifact_path)
        cols = bundle.get("feature_columns", FEATURE_COLUMNS)
        vec = np.array([[float(features.get(col, 0.0)) for col in cols]], dtype=np.float64)

        scaled = bundle["scaler"].transform(vec)
        rf_prob = float(bundle["random_forest"].predict_proba(scaled)[0, 1])

        raw_iso = float(bundle["isolation_forest"].decision_function(scaled)[0])
        iso_min = float(bundle.get("iso_min", -0.25))
        iso_max = float(bundle.get("iso_max", 0.25))
        span = max(iso_max - iso_min, 1e-6)
        # Higher decision_function => more normal; invert to [0, 1] anomaly score
        anomaly_score = float(np.clip((iso_max - raw_iso) / span, 0.0, 1.0))

        # Top contributing model features for explainability
        importances = bundle.get("feature_importances", [])
        top_signals = []
        for item in importances[:4]:
            feat = item["feature"]
            val = features.get(feat, 0.0)
            if val > 0:
                top_signals.append({"feature": feat, "value": val, "weight": item["importance"]})

        return {
            "fraud_probability": round(rf_prob, 4),
            "anomaly_score": round(anomaly_score, 4),
            "model_version": bundle.get("version", "unknown"),
            "top_signals": top_signals,
        }


predictor = FraudModelPredictor()
