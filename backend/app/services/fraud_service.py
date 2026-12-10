import uuid
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.ml.features.feature_engineer import build_feature_dict
from app.ml.inference.predictor import predictor
from app.ml.training.trainer import train_and_persist_models
from app.models.fraud import Alert, FraudPrediction, FraudRule, ModelVersion
from app.models.investigation import Investigation, InvestigationNote
from app.models.transaction import Transaction
from app.models.user import User
from app.repositories.fraud_repo import FraudRepository
from app.schemas.fraud import AlertUpdate, FraudRuleUpdate
from app.services.audit_service import AuditService
from app.services.rule_engine import ensure_default_rules, evaluate_rules
from app.services.stream_service import stream_service
from app.utils.geo import haversine_km


def risk_category_from_score(score: float) -> str:
    if score >= 82.0:
        return "critical"
    if score >= 60.0:
        return "high"
    if score >= 30.0:
        return "medium"
    return "low"


class FraudService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = FraudRepository(db)

    def ensure_active_model(self) -> ModelVersion:
        active = self.repo.get_active_model()
        if active and Path(active.artifact_path).exists():
            return active

        # Train baseline model if missing
        result = train_and_persist_models(n_samples=6000)
        self.db.query(ModelVersion).update({"is_active": False})
        mv = ModelVersion(
            version=result["version"],
            algorithm_summary=result["algorithm_summary"],
            is_active=True,
            metrics=result["metrics"],
            feature_importances=result["feature_importances"],
            artifact_path=result["artifact_path"],
            training_samples=result["training_samples"],
        )
        self.db.add(mv)
        self.db.flush()
        predictor.clear_cache()
        return mv

    def retrain_model(self, actor: User, ip_address: str = "127.0.0.1") -> ModelVersion:
        result = train_and_persist_models(n_samples=6000)
        self.db.query(ModelVersion).update({"is_active": False})
        mv = ModelVersion(
            version=result["version"],
            algorithm_summary=result["algorithm_summary"],
            is_active=True,
            metrics=result["metrics"],
            feature_importances=result["feature_importances"],
            artifact_path=result["artifact_path"],
            training_samples=result["training_samples"],
        )
        self.db.add(mv)
        self.db.flush()

        AuditService.log(
            self.db,
            action="ML_MODEL_RETRAINED",
            entity_type="model_version",
            entity_id=mv.id,
            user_id=actor.id,
            details={"version": mv.version, "roc_auc": mv.metrics.get("roc_auc"), "recall": mv.metrics.get("recall")},
            ip_address=ip_address,
        )
        self.db.commit()
        predictor.clear_cache()
        self.db.refresh(mv)
        return mv

    def score_transaction(
        self,
        tx: Transaction,
        behavioral_ctx: dict,
        *,
        emit_events: bool = True,
    ) -> tuple[FraudPrediction, Alert | None, Investigation | None]:
        """
        Execute hybrid Rule-Based + ML (Isolation Forest + Random Forest) fraud scoring
        for a transaction, persisting explainable prediction reasons, optional alerts,
        and investigation queue cases without auto-convicting transactions.
        """
        rules = ensure_default_rules(self.db)
        active_model = self.ensure_active_model()

        last_tx: Transaction | None = behavioral_ctx.get("last_tx")
        geo_dist = 0.0
        if last_tx is not None:
            geo_dist = haversine_km(last_tx.latitude, last_tx.longitude, tx.latitude, tx.longitude)

        home_country = behavioral_ctx.get("home_country", "US")
        is_foreign = tx.location_country.upper() != str(home_country).upper()
        known_devices: set[str] = behavioral_ctx.get("known_devices", set())
        is_new_device = bool(known_devices) and (tx.device_info not in known_devices)

        tx_time = tx.timestamp if tx.timestamp.tzinfo else tx.timestamp.replace(tzinfo=timezone.utc)

        features = build_feature_dict(
            amount=float(tx.amount),
            avg_customer_amount=float(behavioral_ctx.get("avg_amount", 220.0)),
            tx_count_1h=int(behavioral_ctx.get("tx_count_1h", 0)) + 1,
            tx_count_24h=int(behavioral_ctx.get("tx_count_24h", 0)) + 1,
            failed_tx_count_24h=int(behavioral_ctx.get("failed_tx_count_24h", 0))
            + (1 if tx.status == "failed" else 0),
            geo_distance_km=geo_dist,
            is_foreign_country=is_foreign,
            hour_of_day=tx_time.hour,
            is_new_device=is_new_device,
            transaction_type=tx.transaction_type,
            merchant_category=tx.merchant_category,
        )

        # 1. Rule-Based Score
        rule_score, reasons = evaluate_rules(rules, features)

        # 2. ML Ensemble Inference (Random Forest + Isolation Forest)
        ml_res = predictor.predict(features, active_model.artifact_path)
        fraud_prob = float(ml_res["fraud_probability"])
        anomaly_score = float(ml_res["anomaly_score"])

        # Weighted Hybrid Risk Score (0 - 100)
        combined = (
            (fraud_prob * 100.0) * 0.45
            + (anomaly_score * 100.0) * 0.20
            + rule_score * 0.35
        )
        # Multi-rule escalation: if >= 3 fraud rules trigger simultaneously (rule_score >= 55),
        # ensure analyst queue review even for customers with sparse prior history.
        if rule_score >= 55.0:
            combined = max(combined, min(95.0, rule_score + 6.0))
        risk_score = round(min(100.0, max(0.0, combined)), 2)
        risk_cat = risk_category_from_score(risk_score)

        # Explainable ML reasons
        if fraud_prob >= 0.40:
            reasons.append(
                {
                    "code": "ML_RF_HIGH_PROBABILITY",
                    "source": "ml_supervised",
                    "severity": "critical" if fraud_prob >= 0.75 else "high",
                    "description": (
                        f"Random Forest classifier estimated {fraud_prob * 100:.1f}% fraud probability "
                        f"(amount ratio {features['amount_to_avg_ratio']:.1f}x, 1h velocity {int(features['tx_count_1h'])})."
                    ),
                    "contribution": round(fraud_prob * 45.0, 2),
                }
            )
        if anomaly_score >= 0.55:
            reasons.append(
                {
                    "code": "ML_ISOLATION_ANOMALY",
                    "source": "ml_anomaly",
                    "severity": "high" if anomaly_score >= 0.78 else "medium",
                    "description": (
                        f"Isolation Forest flagged anomalous behavioral profile "
                        f"(anomaly index {anomaly_score * 100:.0f}/100)."
                    ),
                    "contribution": round(anomaly_score * 20.0, 2),
                }
            )
        if is_new_device and risk_score >= 30.0:
            reasons.append(
                {
                    "code": "UNRECOGNIZED_DEVICE",
                    "source": "baseline",
                    "severity": "medium",
                    "description": f"Transaction originated from a previously unseen device: {tx.device_info}.",
                    "contribution": 5.0,
                }
            )
        if not reasons:
            reasons.append(
                {
                    "code": "NORMAL_BEHAVIOR_BASELINE",
                    "source": "baseline",
                    "severity": "low",
                    "description": "Transaction aligns with customer's historical spend, velocity, and geographic baseline.",
                    "contribution": 0.0,
                }
            )

        prediction = FraudPrediction(
            transaction_id=tx.id,
            model_version_id=active_model.id,
            fraud_probability=fraud_prob,
            anomaly_score=anomaly_score,
            rule_score=rule_score,
            risk_score=risk_score,
            risk_category=risk_cat,
            detection_reasons=reasons,
            feature_snapshot=features,
            predicted_at=datetime.now(timezone.utc),
        )
        self.db.add(prediction)
        self.db.flush()

        alert: Alert | None = None
        investigation: Investigation | None = None

        # Mark suspicious transactions as 'flagged' for analyst review (never auto-confirm fraud)
        if risk_cat in ("high", "critical") and tx.status == "completed":
            tx.status = "flagged"

        if risk_score >= 45.0:
            sev = "critical" if risk_cat == "critical" else ("high" if risk_cat == "high" else "medium")
            top_reason = reasons[0]["description"]
            alert = Alert(
                transaction_id=tx.id,
                fraud_prediction_id=prediction.id,
                severity=sev,
                status="unread",
                title=f"{sev.upper()} Risk ({risk_score:.0f}/100) — {tx.merchant} (${float(tx.amount):,.2f})",
                description=top_reason,
            )
            self.db.add(alert)
            self.db.flush()

        if risk_cat in ("high", "critical"):
            case_num = f"CASE-{datetime.now(timezone.utc).strftime('%y%m%d')}-{str(tx.id)[:6].upper()}"
            investigation = Investigation(
                case_number=case_num,
                transaction_id=tx.id,
                status="open",
                priority="critical" if risk_cat == "critical" else "high",
                risk_score=risk_score,
            )
            self.db.add(investigation)
            self.db.flush()

            note = InvestigationNote(
                investigation_id=investigation.id,
                author_id=None,
                note_type="status_change",
                content=(
                    f"Case automatically opened for analyst review (Risk Score: {risk_score:.1f}/100, "
                    f"Category: {risk_cat.upper()}, Model: {active_model.version})."
                ),
            )
            self.db.add(note)
            self.db.flush()

        if emit_events:
            if alert:
                stream_service.publish_sync(
                    "alert_created",
                    {
                        "alert_id": str(alert.id),
                        "transaction_id": str(tx.id),
                        "transaction_ref": tx.transaction_ref,
                        "severity": alert.severity,
                        "title": alert.title,
                        "risk_score": risk_score,
                    },
                )
            if investigation:
                stream_service.publish_sync(
                    "investigation_opened",
                    {
                        "investigation_id": str(investigation.id),
                        "case_number": investigation.case_number,
                        "priority": investigation.priority,
                        "risk_score": risk_score,
                    },
                )

        return prediction, alert, investigation

    def list_rules(self) -> list[FraudRule]:
        ensure_default_rules(self.db)
        self.db.commit()
        return self.repo.list_rules()

    def update_rule(
        self,
        rule_id: uuid.UUID,
        payload: FraudRuleUpdate,
        actor: User,
        ip_address: str = "127.0.0.1",
    ) -> FraudRule:
        rule = self.repo.get_rule_by_id(rule_id)
        if not rule:
            raise NotFoundError("Fraud rule not found")

        changes: dict = {}
        if payload.is_enabled is not None:
            rule.is_enabled = payload.is_enabled
            changes["is_enabled"] = payload.is_enabled
        if payload.threshold_value is not None:
            rule.threshold_value = payload.threshold_value
            changes["threshold_value"] = payload.threshold_value
        if payload.weight is not None:
            rule.weight = payload.weight
            changes["weight"] = payload.weight

        AuditService.log(
            self.db,
            action="FRAUD_RULE_UPDATED",
            entity_type="fraud_rule",
            entity_id=rule.id,
            user_id=actor.id,
            details={"rule_key": rule.rule_key, **changes},
            ip_address=ip_address,
        )
        self.db.commit()
        self.db.refresh(rule)
        return rule

    def update_alert(
        self,
        alert_id: uuid.UUID,
        payload: AlertUpdate,
        actor: User,
        ip_address: str = "127.0.0.1",
    ) -> Alert:
        alert = self.repo.get_alert_by_id(alert_id)
        if not alert:
            raise NotFoundError("Alert not found")

        prev_status = alert.status
        alert.status = payload.status
        if payload.status in ("acknowledged", "dismissed", "escalated"):
            alert.acknowledged_at = datetime.now(timezone.utc)

        AuditService.log(
            self.db,
            action="ALERT_UPDATED",
            entity_type="alert",
            entity_id=alert.id,
            user_id=actor.id,
            details={"from": prev_status, "to": payload.status},
            ip_address=ip_address,
        )
        self.db.commit()
        self.db.refresh(alert)
        return alert
