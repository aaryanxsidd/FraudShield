from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
from imblearn.over_sampling import SMOTE
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

from app.core.config import settings
from app.ml.evaluation.evaluator import evaluate_classifier
from app.ml.features.feature_engineer import FEATURE_COLUMNS
from app.ml.preprocessing.synthetic_data import generate_synthetic_fraud_dataset


def train_and_persist_models(
    *,
    n_samples: int = 6000,
    version_tag: str | None = None,
    artifacts_dir: str | None = None,
) -> dict[str, Any]:
    """
    Train Isolation Forest (anomaly detection) + SMOTE-balanced Random Forest (supervised
    fraud classification) on synthetic banking data, evaluate on stratified holdout set,
    and persist the unified bundle via Joblib.
    """
    df = generate_synthetic_fraud_dataset(n_samples=n_samples, fraud_ratio=0.055, seed=42)
    X = df[FEATURE_COLUMNS].to_numpy(dtype=np.float64)
    y = df["is_fraud"].to_numpy(dtype=int)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, stratify=y, random_state=42
    )

    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    # 1. Unsupervised Anomaly Detection: Isolation Forest
    iso_forest = IsolationForest(
        n_estimators=160,
        contamination=0.06,
        random_state=42,
        n_jobs=-1,
    )
    iso_forest.fit(X_train_scaled)
    train_raw_iso = iso_forest.decision_function(X_train_scaled)
    iso_min = float(np.percentile(train_raw_iso, 1))
    iso_max = float(np.percentile(train_raw_iso, 99))

    # 2. Class Imbalance Handling + Supervised Random Forest
    smote = SMOTE(sampling_strategy=0.5, random_state=42)
    X_train_res, y_train_res = smote.fit_resample(X_train_scaled, y_train)

    rf_clf = RandomForestClassifier(
        n_estimators=220,
        max_depth=12,
        min_samples_leaf=3,
        class_weight="balanced_subsample",
        random_state=42,
        n_jobs=-1,
    )
    rf_clf.fit(X_train_res, y_train_res)

    # Evaluate supervised classifier + anomaly contribution on holdout test set
    test_probs = rf_clf.predict_proba(X_test_scaled)[:, 1]
    metrics = evaluate_classifier(y_test, test_probs, threshold=0.45)

    # Also compute anomaly detection rate on fraud vs legit test cases
    test_iso = iso_forest.predict(X_test_scaled)  # -1 is anomaly
    fraud_anomaly_recall = float((test_iso[y_test == 1] == -1).mean())
    metrics["isolation_forest_fraud_capture_rate"] = round(fraud_anomaly_recall, 4)

    importances = [
        {"feature": feat, "importance": round(float(imp), 4)}
        for feat, imp in sorted(
            zip(FEATURE_COLUMNS, rf_clf.feature_importances_),
            key=lambda x: x[1],
            reverse=True,
        )
    ]

    version = version_tag or f"v{datetime.now(timezone.utc).strftime('%Y%m%d.%H%M%S')}"
    out_dir = Path(artifacts_dir or settings.ML_ARTIFACTS_DIR)
    out_dir.mkdir(parents=True, exist_ok=True)
    artifact_path = out_dir / f"fraud_ensemble_{version}.joblib"

    bundle = {
        "version": version,
        "feature_columns": FEATURE_COLUMNS,
        "scaler": scaler,
        "isolation_forest": iso_forest,
        "iso_min": iso_min,
        "iso_max": iso_max,
        "random_forest": rf_clf,
        "metrics": metrics,
        "feature_importances": importances,
        "training_samples": int(len(X_train)),
        "trained_at": datetime.now(timezone.utc).isoformat(),
    }
    joblib.dump(bundle, artifact_path, compress=3)

    return {
        "version": version,
        "algorithm_summary": "IsolationForest (unsupervised) + SMOTE + RandomForestClassifier (supervised)",
        "metrics": metrics,
        "feature_importances": importances,
        "artifact_path": str(artifact_path),
        "training_samples": int(len(X_train)),
    }
