from sqlalchemy.orm import Session

from app.models.fraud import FraudRule

DEFAULT_RULES: list[dict] = [
    {
        "rule_key": "large_amount",
        "name": "Unusually Large Transaction",
        "description": "Triggers when transaction amount exceeds the configured institutional threshold.",
        "is_enabled": True,
        "threshold_value": 5000.0,
        "weight": 22.0,
        "config": {"unit": "USD"},
    },
    {
        "rule_key": "short_burst_velocity",
        "name": "Short-Window Velocity Burst",
        "description": "Detects multiple rapid transactions within a 1-hour rolling window.",
        "is_enabled": True,
        "threshold_value": 3.0,
        "weight": 20.0,
        "config": {"window_hours": 1},
    },
    {
        "rule_key": "unusual_geography",
        "name": "Unusual Geographic Activity",
        "description": "Flags long-distance impossible travel or sudden foreign country activity.",
        "is_enabled": True,
        "threshold_value": 800.0,
        "weight": 20.0,
        "config": {"unit": "km"},
    },
    {
        "rule_key": "abnormal_frequency_24h",
        "name": "Abnormal 24h Transaction Frequency",
        "description": "Detects elevated daily transaction volume beyond normal account cadence.",
        "is_enabled": True,
        "threshold_value": 8.0,
        "weight": 16.0,
        "config": {"window_hours": 24},
    },
    {
        "rule_key": "spending_pattern_spike",
        "name": "Sudden Spending Pattern Change",
        "description": "Triggers when transaction amount exceeds a multiple of the customer's historical average.",
        "is_enabled": True,
        "threshold_value": 4.0,
        "weight": 20.0,
        "config": {"unit": "ratio"},
    },
    {
        "rule_key": "repeated_failed_attempts",
        "name": "Repeated Failed Transactions",
        "description": "Detects card-testing or credential stuffing via repeated failed attempts in 24 hours.",
        "is_enabled": True,
        "threshold_value": 2.0,
        "weight": 18.0,
        "config": {"window_hours": 24},
    },
]


def ensure_default_rules(db: Session) -> list[FraudRule]:
    rules: list[FraudRule] = []
    for item in DEFAULT_RULES:
        existing = db.query(FraudRule).filter(FraudRule.rule_key == item["rule_key"]).first()
        if not existing:
            existing = FraudRule(**item)
            db.add(existing)
            db.flush()
        rules.append(existing)
    return rules


def evaluate_rules(rules: list[FraudRule], features: dict[str, float]) -> tuple[float, list[dict]]:
    """Evaluate active configurable fraud rules and return (rule_score_0_100, reasons)."""
    total_score = 0.0
    reasons: list[dict] = []

    amount = features.get("amount", 0.0)
    tx_1h = features.get("tx_count_1h", 0.0)
    tx_24h = features.get("tx_count_24h", 0.0)
    failed_24h = features.get("failed_tx_count_24h", 0.0)
    geo_km = features.get("geo_distance_km", 0.0)
    is_foreign = features.get("is_foreign_country", 0.0) >= 1.0
    spend_ratio = features.get("amount_to_avg_ratio", 0.0)

    for rule in rules:
        if not rule.is_enabled:
            continue

        triggered = False
        detail = ""
        severity = "medium"

        if rule.rule_key == "large_amount" and amount >= rule.threshold_value:
            triggered = True
            severity = "high" if amount >= rule.threshold_value * 2 else "medium"
            detail = f"Transaction amount ${amount:,.2f} exceeds ${rule.threshold_value:,.2f} threshold."

        elif rule.rule_key == "short_burst_velocity" and tx_1h >= rule.threshold_value:
            triggered = True
            severity = "high" if tx_1h >= rule.threshold_value + 2 else "medium"
            detail = f"High short-term velocity: {int(tx_1h)} transactions in the past 1 hour (limit {int(rule.threshold_value)})."

        elif rule.rule_key == "unusual_geography" and (geo_km >= rule.threshold_value or is_foreign):
            triggered = True
            severity = "critical" if geo_km >= 2500 else "high"
            detail = f"Geographic shift of {geo_km:,.0f} km from recent customer activity" + (
                " in an unfamiliar foreign jurisdiction." if is_foreign else "."
            )

        elif rule.rule_key == "abnormal_frequency_24h" and tx_24h >= rule.threshold_value:
            triggered = True
            severity = "medium"
            detail = f"Abnormal 24-hour cadence: {int(tx_24h)} transactions (threshold {int(rule.threshold_value)})."

        elif rule.rule_key == "spending_pattern_spike" and spend_ratio >= rule.threshold_value:
            triggered = True
            severity = "high" if spend_ratio >= rule.threshold_value * 2 else "medium"
            detail = f"Amount is {spend_ratio:.1f}x higher than customer's historical average spend."

        elif rule.rule_key == "repeated_failed_attempts" and failed_24h >= rule.threshold_value:
            triggered = True
            severity = "high"
            detail = f"{int(failed_24h)} failed transaction attempts detected in the last 24 hours."

        if triggered:
            total_score += rule.weight
            reasons.append(
                {
                    "code": rule.rule_key.upper(),
                    "source": "rule",
                    "severity": severity,
                    "description": detail,
                    "contribution": round(rule.weight, 2),
                }
            )

    return min(100.0, round(total_score, 2)), reasons
