import math

import numpy as np
import pandas as pd

from app.ml.features.feature_engineer import FEATURE_COLUMNS


def generate_synthetic_fraud_dataset(n_samples: int = 6000, fraud_ratio: float = 0.055, seed: int = 42) -> pd.DataFrame:
    """
    Generate a realistic, imbalanced synthetic banking transaction dataset for model training
    and evaluation. Includes legitimate patterns and diverse fraud typologies (card-not-present
    spikes, account takeover velocity bursts, impossible travel, repeated failed probes).
    """
    rng = np.random.default_rng(seed)
    n_fraud = max(int(n_samples * fraud_ratio), 50)
    n_legit = n_samples - n_fraud

    # Legitimate transactions
    legit_avg_spend = rng.lognormal(mean=4.8, sigma=0.65, size=n_legit)
    legit_ratio = rng.lognormal(mean=-0.05, sigma=0.45, size=n_legit).clip(0.1, 4.0)
    legit_amount = (legit_avg_spend * legit_ratio).clip(5.0, 12000.0)
    legit_tx_1h = rng.poisson(lam=0.35, size=n_legit).clip(0, 4)
    legit_tx_24h = (legit_tx_1h + rng.poisson(lam=1.6, size=n_legit)).clip(0, 14)
    legit_failed_24h = rng.choice([0, 1], size=n_legit, p=[0.95, 0.05])
    legit_geo = rng.exponential(scale=18.0, size=n_legit).clip(0.0, 350.0)
    legit_foreign = rng.choice([0, 1], size=n_legit, p=[0.96, 0.04])
    legit_hour = rng.choice(np.arange(24), size=n_legit, p=_hour_weights(is_fraud=False))
    legit_new_device = rng.choice([0, 1], size=n_legit, p=[0.93, 0.07])
    legit_tx_type = rng.choice([0, 1, 2, 3], size=n_legit, p=[0.18, 0.14, 0.23, 0.45])
    legit_high_risk_mcc = rng.choice([0, 1], size=n_legit, p=[0.90, 0.10])

    legit_df = _assemble_df(
        amount=legit_amount,
        ratio=legit_ratio,
        tx_1h=legit_tx_1h,
        tx_24h=legit_tx_24h,
        failed_24h=legit_failed_24h,
        geo=legit_geo,
        foreign=legit_foreign,
        hour=legit_hour,
        new_device=legit_new_device,
        tx_type=legit_tx_type,
        high_risk_mcc=legit_high_risk_mcc,
        label=0,
    )

    # Fraudulent transactions (mixed attack patterns)
    fraud_avg_spend = rng.lognormal(mean=4.9, sigma=0.7, size=n_fraud)
    fraud_ratio_arr = rng.lognormal(mean=1.45, sigma=0.65, size=n_fraud).clip(1.2, 22.0)
    fraud_amount = (fraud_avg_spend * fraud_ratio_arr).clip(180.0, 95000.0)
    fraud_tx_1h = rng.poisson(lam=3.4, size=n_fraud).clip(1, 18)
    fraud_tx_24h = (fraud_tx_1h + rng.poisson(lam=6.5, size=n_fraud)).clip(2, 40)
    fraud_failed_24h = rng.choice([0, 1, 2, 3, 4], size=n_fraud, p=[0.25, 0.25, 0.22, 0.18, 0.10])
    fraud_geo = rng.gamma(shape=2.5, scale=950.0, size=n_fraud).clip(50.0, 14000.0)
    fraud_foreign = rng.choice([0, 1], size=n_fraud, p=[0.32, 0.68])
    fraud_hour = rng.choice(np.arange(24), size=n_fraud, p=_hour_weights(is_fraud=True))
    fraud_new_device = rng.choice([0, 1], size=n_fraud, p=[0.28, 0.72])
    fraud_tx_type = rng.choice([0, 1, 2, 3], size=n_fraud, p=[0.02, 0.18, 0.42, 0.38])
    fraud_high_risk_mcc = rng.choice([0, 1], size=n_fraud, p=[0.35, 0.65])

    fraud_df = _assemble_df(
        amount=fraud_amount,
        ratio=fraud_ratio_arr,
        tx_1h=fraud_tx_1h,
        tx_24h=fraud_tx_24h,
        failed_24h=fraud_failed_24h,
        geo=fraud_geo,
        foreign=fraud_foreign,
        hour=fraud_hour,
        new_device=fraud_new_device,
        tx_type=fraud_tx_type,
        high_risk_mcc=fraud_high_risk_mcc,
        label=1,
    )

    combined = pd.concat([legit_df, fraud_df], ignore_index=True)
    return combined.sample(frac=1.0, random_state=seed).reset_index(drop=True)


def _hour_weights(is_fraud: bool) -> np.ndarray:
    hours = np.arange(24)
    if is_fraud:
        # Higher nocturnal concentration (00:00 - 05:00)
        weights = np.where((hours >= 0) & (hours <= 5), 2.4, 0.75)
    else:
        # Normal daytime banking curve
        weights = np.where((hours >= 8) & (hours <= 21), 1.6, 0.35)
    return weights / weights.sum()


def _assemble_df(
    *,
    amount,
    ratio,
    tx_1h,
    tx_24h,
    failed_24h,
    geo,
    foreign,
    hour,
    new_device,
    tx_type,
    high_risk_mcc,
    label: int,
) -> pd.DataFrame:
    angles = 2.0 * math.pi * (hour % 24) / 24.0
    df = pd.DataFrame(
        {
            "amount": np.round(amount, 2),
            "log_amount": np.round(np.log1p(amount), 4),
            "amount_to_avg_ratio": np.round(ratio, 4),
            "tx_count_1h": tx_1h.astype(float),
            "tx_count_24h": tx_24h.astype(float),
            "failed_tx_count_24h": failed_24h.astype(float),
            "geo_distance_km": np.round(geo, 2),
            "is_foreign_country": foreign.astype(float),
            "hour_sin": np.round(np.sin(angles), 4),
            "hour_cos": np.round(np.cos(angles), 4),
            "is_new_device": new_device.astype(float),
            "tx_type_code": tx_type.astype(float),
            "high_risk_mcc": high_risk_mcc.astype(float),
            "is_fraud": np.full(len(amount), label, dtype=int),
        }
    )
    return df[FEATURE_COLUMNS + ["is_fraud"]]
