import math
from typing import Any

import numpy as np
import pandas as pd

FEATURE_COLUMNS: list[str] = [
    "amount",
    "log_amount",
    "amount_to_avg_ratio",
    "tx_count_1h",
    "tx_count_24h",
    "failed_tx_count_24h",
    "geo_distance_km",
    "is_foreign_country",
    "hour_sin",
    "hour_cos",
    "is_new_device",
    "tx_type_code",
    "high_risk_mcc",
]

TX_TYPE_MAP: dict[str, int] = {
    "deposit": 0,
    "withdrawal": 1,
    "bank_transfer": 2,
    "card_payment": 3,
}

HIGH_RISK_CATEGORIES: set[str] = {
    "crypto",
    "wire_transfer",
    "gambling",
    "luxury_goods",
    "electronics",
    "gift_cards",
}


def build_feature_dict(
    *,
    amount: float,
    avg_customer_amount: float,
    tx_count_1h: int,
    tx_count_24h: int,
    failed_tx_count_24h: int,
    geo_distance_km: float,
    is_foreign_country: bool,
    hour_of_day: int,
    is_new_device: bool,
    transaction_type: str,
    merchant_category: str,
) -> dict[str, float]:
    safe_avg = max(avg_customer_amount, 50.0)
    angle = 2.0 * math.pi * (hour_of_day % 24) / 24.0
    return {
        "amount": float(amount),
        "log_amount": float(math.log1p(max(amount, 0.0))),
        "amount_to_avg_ratio": float(round(amount / safe_avg, 4)),
        "tx_count_1h": float(tx_count_1h),
        "tx_count_24h": float(tx_count_24h),
        "failed_tx_count_24h": float(failed_tx_count_24h),
        "geo_distance_km": float(round(geo_distance_km, 2)),
        "is_foreign_country": 1.0 if is_foreign_country else 0.0,
        "hour_sin": float(round(math.sin(angle), 4)),
        "hour_cos": float(round(math.cos(angle), 4)),
        "is_new_device": 1.0 if is_new_device else 0.0,
        "tx_type_code": float(TX_TYPE_MAP.get(transaction_type, 3)),
        "high_risk_mcc": 1.0 if merchant_category.lower() in HIGH_RISK_CATEGORIES else 0.0,
    }


def feature_dict_to_dataframe(features: dict[str, Any]) -> pd.DataFrame:
    row = {col: float(features.get(col, 0.0)) for col in FEATURE_COLUMNS}
    return pd.DataFrame([row], columns=FEATURE_COLUMNS)


def dataframe_to_feature_matrix(df: pd.DataFrame) -> np.ndarray:
    return df[FEATURE_COLUMNS].to_numpy(dtype=np.float64)
