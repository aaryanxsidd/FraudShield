import numpy as np
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
)


def evaluate_classifier(y_true: np.ndarray, y_prob: np.ndarray, threshold: float = 0.45) -> dict:
    """
    Evaluate fraud classification performance prioritizing meaningful recall while monitoring
    false positives.
    """
    y_pred = (y_prob >= threshold).astype(int)
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    tn, fp, fn, tp = [int(v) for v in cm.ravel()]

    precision_vals, recall_vals, _ = precision_recall_curve(y_true, y_prob)
    # Downsample PR curve to <= 30 evenly spaced points for responsive frontend rendering
    step = max(1, len(precision_vals) // 30)
    pr_curve = [
        {"recall": round(float(r), 4), "precision": round(float(p), 4)}
        for p, r in zip(precision_vals[::step], recall_vals[::step])
    ]
    if pr_curve[-1]["recall"] != round(float(recall_vals[-1]), 4):
        pr_curve.append(
            {"recall": round(float(recall_vals[-1]), 4), "precision": round(float(precision_vals[-1]), 4)}
        )

    false_positive_rate = round(fp / max(fp + tn, 1), 4)

    return {
        "threshold": threshold,
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4),
        "false_positive_rate": false_positive_rate,
        "confusion_matrix": {"tn": tn, "fp": fp, "fn": fn, "tp": tp},
        "precision_recall_curve": pr_curve,
        "test_samples": int(len(y_true)),
        "test_fraud_count": int(y_true.sum()),
    }
