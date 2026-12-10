from datetime import datetime
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.schemas.analytics import (
    AnalyticsDistributionResponse,
    ExecutiveKPIs,
    GeoDistributionPoint,
    MerchantRiskRankPoint,
    RiskSegmentPoint,
    TrendPoint,
    TypeDistributionPoint,
)


class SQLAnalyticsEngine:
    """
    Enterprise SQL analytics module utilizing CTEs, multi-table JOINs, window functions,
    ranking, and time-series aggregations over PostgreSQL / SQLite.
    """

    def __init__(self, db: Session):
        self.db = db
        self.dialect = db.bind.dialect.name if db.bind else "sqlite"

    def _build_filters(
        self,
        *,
        start_date: datetime | None,
        end_date: datetime | None,
        transaction_type: str | None,
        risk_category: str | None,
    ) -> tuple[str, dict[str, Any]]:
        clauses = ["1=1"]
        params: dict[str, Any] = {}
        if start_date is not None:
            clauses.append("t.timestamp >= :start_date")
            params["start_date"] = start_date
        if end_date is not None:
            clauses.append("t.timestamp <= :end_date")
            params["end_date"] = end_date
        if transaction_type:
            clauses.append("t.transaction_type = :tx_type")
            params["tx_type"] = transaction_type
        if risk_category:
            clauses.append("fp.risk_category = :risk_cat")
            params["risk_cat"] = risk_category
        return " AND ".join(clauses), params

    def get_executive_kpis(
        self,
        *,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        transaction_type: str | None = None,
        risk_category: str | None = None,
    ) -> ExecutiveKPIs:
        where_sql, params = self._build_filters(
            start_date=start_date,
            end_date=end_date,
            transaction_type=transaction_type,
            risk_category=risk_category,
        )

        sql = text(
            f"""
            WITH filtered_tx AS (
                SELECT
                    t.id,
                    t.amount,
                    t.status,
                    COALESCE(fp.risk_category, 'low') AS risk_category,
                    inv.status AS inv_status
                FROM transactions t
                LEFT JOIN fraud_predictions fp ON fp.transaction_id = t.id
                LEFT JOIN investigations inv ON inv.transaction_id = t.id
                WHERE {where_sql}
            )
            SELECT
                COUNT(*) AS total_transactions,
                COALESCE(SUM(amount), 0) AS total_value,
                COALESCE(AVG(amount), 0) AS avg_value,
                SUM(CASE WHEN risk_category IN ('high', 'critical') OR status = 'flagged' THEN 1 ELSE 0 END) AS suspicious_count,
                SUM(CASE WHEN inv_status = 'confirmed_fraud' THEN 1 ELSE 0 END) AS confirmed_fraud_cases,
                SUM(CASE WHEN inv_status = 'false_positive' THEN 1 ELSE 0 END) AS false_positive_cases,
                SUM(CASE WHEN inv_status IN ('open', 'under_investigation') THEN 1 ELSE 0 END) AS open_investigations,
                COALESCE(SUM(CASE WHEN inv_status = 'confirmed_fraud' THEN amount ELSE 0 END), 0) AS confirmed_losses,
                COALESCE(SUM(CASE WHEN status = 'blocked' OR (risk_category = 'critical' AND inv_status != 'false_positive') THEN amount ELSE 0 END), 0) AS prevented_value
            FROM filtered_tx
            """
        )
        row = self.db.execute(sql, params).mappings().one()

        total_tx = int(row["total_transactions"] or 0)
        suspicious = int(row["suspicious_count"] or 0)
        confirmed = int(row["confirmed_fraud_cases"] or 0)
        false_pos = int(row["false_positive_cases"] or 0)
        reviewed = confirmed + false_pos

        fraud_rate_pct = round((confirmed / total_tx) * 100.0, 2) if total_tx > 0 else 0.0
        if reviewed > 0:
            fp_rate_pct = round((false_pos / reviewed) * 100.0, 2)
        elif suspicious > 0:
            fp_rate_pct = 0.0
        else:
            fp_rate_pct = 0.0

        return ExecutiveKPIs(
            total_transactions=total_tx,
            total_transaction_value=round(float(row["total_value"] or 0.0), 2),
            suspicious_transaction_count=suspicious,
            confirmed_fraud_cases=confirmed,
            false_positive_cases=false_pos,
            open_investigations=int(row["open_investigations"] or 0),
            fraud_rate_pct=fraud_rate_pct,
            false_positive_rate_pct=fp_rate_pct,
            estimated_fraud_losses=round(float(row["confirmed_losses"] or 0.0), 2),
            prevented_fraud_value=round(float(row["prevented_value"] or 0.0), 2),
            avg_transaction_value=round(float(row["avg_value"] or 0.0), 2),
        )

    def get_trends(
        self,
        *,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        transaction_type: str | None = None,
        risk_category: str | None = None,
    ) -> list[TrendPoint]:
        where_sql, params = self._build_filters(
            start_date=start_date,
            end_date=end_date,
            transaction_type=transaction_type,
            risk_category=risk_category,
        )
        bucket_expr = (
            "TO_CHAR(t.timestamp, 'YYYY-MM-DD')"
            if self.dialect == "postgresql"
            else "strftime('%Y-%m-%d', t.timestamp)"
        )

        sql = text(
            f"""
            WITH daily_agg AS (
                SELECT
                    {bucket_expr} AS period,
                    COUNT(*) AS total_transactions,
                    SUM(CASE WHEN COALESCE(fp.risk_category, 'low') IN ('high', 'critical') THEN 1 ELSE 0 END) AS suspicious_count,
                    SUM(CASE WHEN inv.status = 'confirmed_fraud' THEN 1 ELSE 0 END) AS confirmed_fraud_count,
                    COALESCE(SUM(t.amount), 0) AS total_volume
                FROM transactions t
                LEFT JOIN fraud_predictions fp ON fp.transaction_id = t.id
                LEFT JOIN investigations inv ON inv.transaction_id = t.id
                WHERE {where_sql}
                GROUP BY {bucket_expr}
            )
            SELECT
                period,
                total_transactions,
                suspicious_count,
                confirmed_fraud_count,
                total_volume,
                AVG(total_volume) OVER (
                    ORDER BY period
                    ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
                ) AS rolling_avg_volume
            FROM daily_agg
            ORDER BY period ASC
            """
        )
        rows = self.db.execute(sql, params).mappings().all()
        points: list[TrendPoint] = []
        for r in rows:
            tot = int(r["total_transactions"] or 0)
            susp = int(r["suspicious_count"] or 0)
            points.append(
                TrendPoint(
                    period=str(r["period"]),
                    total_transactions=tot,
                    suspicious_count=susp,
                    confirmed_fraud_count=int(r["confirmed_fraud_count"] or 0),
                    total_volume=round(float(r["total_volume"] or 0.0), 2),
                    fraud_rate_pct=round((susp / tot) * 100.0, 2) if tot > 0 else 0.0,
                    rolling_avg_volume=round(float(r["rolling_avg_volume"] or 0.0), 2),
                )
            )
        return points

    def get_distributions(
        self,
        *,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        transaction_type: str | None = None,
        risk_category: str | None = None,
    ) -> AnalyticsDistributionResponse:
        where_sql, params = self._build_filters(
            start_date=start_date,
            end_date=end_date,
            transaction_type=transaction_type,
            risk_category=risk_category,
        )

        # 1. Distribution by transaction type
        type_sql = text(
            f"""
            SELECT
                t.transaction_type,
                COUNT(*) AS total_count,
                SUM(CASE WHEN COALESCE(fp.risk_category, 'low') IN ('high', 'critical') THEN 1 ELSE 0 END) AS suspicious_count,
                COALESCE(SUM(t.amount), 0) AS total_volume,
                COALESCE(AVG(fp.risk_score), 0) AS avg_risk_score
            FROM transactions t
            LEFT JOIN fraud_predictions fp ON fp.transaction_id = t.id
            WHERE {where_sql}
            GROUP BY t.transaction_type
            ORDER BY total_volume DESC
            """
        )
        by_type = []
        for r in self.db.execute(type_sql, params).mappings().all():
            tot = int(r["total_count"] or 0)
            susp = int(r["suspicious_count"] or 0)
            by_type.append(
                TypeDistributionPoint(
                    transaction_type=str(r["transaction_type"]),
                    total_count=tot,
                    suspicious_count=susp,
                    total_volume=round(float(r["total_volume"] or 0.0), 2),
                    avg_risk_score=round(float(r["avg_risk_score"] or 0.0), 2),
                    fraud_rate_pct=round((susp / tot) * 100.0, 2) if tot > 0 else 0.0,
                )
            )

        # 2. Geographic fraud distribution
        geo_sql = text(
            f"""
            SELECT
                t.location_country AS country,
                COUNT(*) AS total_count,
                SUM(CASE WHEN COALESCE(fp.risk_category, 'low') IN ('high', 'critical') THEN 1 ELSE 0 END) AS suspicious_count,
                COALESCE(SUM(t.amount), 0) AS total_volume,
                COALESCE(AVG(fp.risk_score), 0) AS avg_risk_score
            FROM transactions t
            LEFT JOIN fraud_predictions fp ON fp.transaction_id = t.id
            WHERE {where_sql}
            GROUP BY t.location_country
            ORDER BY suspicious_count DESC, total_volume DESC
            LIMIT 12
            """
        )
        by_country = [
            GeoDistributionPoint(
                country=str(r["country"]),
                total_count=int(r["total_count"] or 0),
                suspicious_count=int(r["suspicious_count"] or 0),
                total_volume=round(float(r["total_volume"] or 0.0), 2),
                avg_risk_score=round(float(r["avg_risk_score"] or 0.0), 2),
            )
            for r in self.db.execute(geo_sql, params).mappings().all()
        ]

        # 3. Customer risk segmentation
        seg_sql = text(
            f"""
            SELECT
                c.risk_category,
                COUNT(DISTINCT c.id) AS customer_count,
                COUNT(t.id) AS transaction_count,
                COALESCE(SUM(t.amount), 0) AS total_volume,
                COALESCE(AVG(fp.risk_score), 0) AS avg_risk_score
            FROM customers c
            LEFT JOIN transactions t ON t.customer_id = c.id
            LEFT JOIN fraud_predictions fp ON fp.transaction_id = t.id
            WHERE ({where_sql}) OR t.id IS NULL
            GROUP BY c.risk_category
            ORDER BY avg_risk_score DESC
            """
        )
        by_segment = [
            RiskSegmentPoint(
                risk_category=str(r["risk_category"]),
                customer_count=int(r["customer_count"] or 0),
                transaction_count=int(r["transaction_count"] or 0),
                total_volume=round(float(r["total_volume"] or 0.0), 2),
                avg_risk_score=round(float(r["avg_risk_score"] or 0.0), 2),
            )
            for r in self.db.execute(seg_sql, params).mappings().all()
        ]

        return AnalyticsDistributionResponse(
            by_type=by_type,
            by_country=by_country,
            by_risk_segment=by_segment,
        )

    def get_merchant_risk_ranking(
        self,
        *,
        limit: int = 12,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        transaction_type: str | None = None,
        risk_category: str | None = None,
    ) -> list[MerchantRiskRankPoint]:
        where_sql, params = self._build_filters(
            start_date=start_date,
            end_date=end_date,
            transaction_type=transaction_type,
            risk_category=risk_category,
        )
        params["limit_val"] = limit

        sql = text(
            f"""
            WITH merchant_stats AS (
                SELECT
                    t.merchant,
                    t.merchant_category,
                    COUNT(*) AS total_count,
                    SUM(CASE WHEN COALESCE(fp.risk_category, 'low') IN ('high', 'critical') THEN 1 ELSE 0 END) AS suspicious_count,
                    COALESCE(SUM(t.amount), 0) AS total_volume,
                    COALESCE(AVG(fp.risk_score), 0) AS avg_risk_score
                FROM transactions t
                LEFT JOIN fraud_predictions fp ON fp.transaction_id = t.id
                WHERE {where_sql}
                GROUP BY t.merchant, t.merchant_category
            ),
            ranked_merchants AS (
                SELECT
                    RANK() OVER (ORDER BY avg_risk_score DESC, suspicious_count DESC, total_volume DESC) AS rnk,
                    merchant,
                    merchant_category,
                    total_count,
                    suspicious_count,
                    total_volume,
                    avg_risk_score
                FROM merchant_stats
            )
            SELECT * FROM ranked_merchants
            ORDER BY rnk ASC
            LIMIT :limit_val
            """
        )
        rows = self.db.execute(sql, params).mappings().all()
        result: list[MerchantRiskRankPoint] = []
        for r in rows:
            tot = int(r["total_count"] or 0)
            susp = int(r["suspicious_count"] or 0)
            result.append(
                MerchantRiskRankPoint(
                    rank=int(r["rnk"]),
                    merchant=str(r["merchant"]),
                    merchant_category=str(r["merchant_category"]),
                    total_count=tot,
                    suspicious_count=susp,
                    total_volume=round(float(r["total_volume"] or 0.0), 2),
                    avg_risk_score=round(float(r["avg_risk_score"] or 0.0), 2),
                    suspicious_rate_pct=round((susp / tot) * 100.0, 2) if tot > 0 else 0.0,
                )
            )
        return result
