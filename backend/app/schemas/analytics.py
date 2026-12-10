from pydantic import BaseModel


class ExecutiveKPIs(BaseModel):
    total_transactions: int
    total_transaction_value: float
    suspicious_transaction_count: int
    confirmed_fraud_cases: int
    false_positive_cases: int
    open_investigations: int
    fraud_rate_pct: float
    false_positive_rate_pct: float
    estimated_fraud_losses: float
    prevented_fraud_value: float
    avg_transaction_value: float


class TrendPoint(BaseModel):
    period: str
    total_transactions: int
    suspicious_count: int
    confirmed_fraud_count: int
    total_volume: float
    fraud_rate_pct: float
    rolling_avg_volume: float


class TypeDistributionPoint(BaseModel):
    transaction_type: str
    total_count: int
    suspicious_count: int
    total_volume: float
    avg_risk_score: float
    fraud_rate_pct: float


class GeoDistributionPoint(BaseModel):
    country: str
    total_count: int
    suspicious_count: int
    total_volume: float
    avg_risk_score: float


class RiskSegmentPoint(BaseModel):
    risk_category: str
    customer_count: int
    transaction_count: int
    total_volume: float
    avg_risk_score: float


class MerchantRiskRankPoint(BaseModel):
    rank: int
    merchant: str
    merchant_category: str
    total_count: int
    suspicious_count: int
    total_volume: float
    avg_risk_score: float
    suspicious_rate_pct: float


class AnalyticsDistributionResponse(BaseModel):
    by_type: list[TypeDistributionPoint]
    by_country: list[GeoDistributionPoint]
    by_risk_segment: list[RiskSegmentPoint]
