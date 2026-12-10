import random
import uuid
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.exceptions import DomainError, NotFoundError
from app.models.customer import Customer
from app.models.transaction import Transaction
from app.models.user import User
from app.repositories.customer_repo import CustomerRepository
from app.repositories.transaction_repo import TransactionRepository
from app.schemas.transaction import (
    FraudPredictionOut,
    TransactionCreate,
    TransactionDetailOut,
    TransactionListItem,
    TransactionSimulateRequest,
)
from app.services.audit_service import AuditService
from app.services.fraud_service import FraudService
from app.services.stream_service import stream_service


class TransactionService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = TransactionRepository(db)
        self.cust_repo = CustomerRepository(db)
        self.fraud_service = FraudService(db)

    def create_transaction(
        self,
        payload: TransactionCreate,
        actor: User,
        ip_address: str = "127.0.0.1",
    ) -> TransactionDetailOut:
        customer = self.cust_repo.get_by_id(payload.customer_id)
        if not customer:
            raise NotFoundError("Customer not found")
        if customer.account_status != "active":
            raise DomainError(f"Customer account status is '{customer.account_status}'; transactions blocked")

        account = self.cust_repo.get_account_by_id(payload.account_id)
        if not account or account.customer_id != customer.id:
            raise NotFoundError("Account not found for specified customer")
        if account.status != "active":
            raise DomainError(f"Bank account status is '{account.status}'; cannot process transaction")

        if payload.transaction_type in ("withdrawal", "bank_transfer", "card_payment"):
            if not payload.simulate_failure and account.current_balance < payload.amount:
                raise DomainError("Insufficient account balance for transaction")

        now = datetime.now(timezone.utc)
        behavioral_ctx = self.repo.get_customer_behavioral_context(customer.id, now)

        tx_ref = f"TXN-{now.strftime('%y%m%d%H%M%S')}-{str(uuid.uuid4())[:6].upper()}"
        initial_status = "failed" if payload.simulate_failure else "completed"

        tx = Transaction(
            transaction_ref=tx_ref,
            customer_id=customer.id,
            account_id=account.id,
            amount=payload.amount,
            currency=payload.currency.upper(),
            transaction_type=payload.transaction_type,
            merchant=payload.merchant.strip(),
            merchant_category=payload.merchant_category.strip().lower(),
            location_country=payload.location_country.upper().strip(),
            location_city=payload.location_city.strip(),
            latitude=payload.latitude,
            longitude=payload.longitude,
            device_info=payload.device_info.strip(),
            ip_address=payload.ip_address.strip(),
            status=initial_status,
            timestamp=now,
        )
        self.db.add(tx)
        self.db.flush()

        # Run Hybrid Fraud Scoring (Rules + Isolation Forest + Random Forest)
        prediction, _alert, _inv = self.fraud_service.score_transaction(tx, behavioral_ctx, emit_events=True)

        # Atomic Balance Update when transaction is not failed
        if tx.status != "failed":
            if tx.transaction_type == "deposit":
                account.current_balance = account.current_balance + tx.amount
            else:
                account.current_balance = account.current_balance - tx.amount

        AuditService.log(
            self.db,
            action="TRANSACTION_PROCESSED",
            entity_type="transaction",
            entity_id=tx.id,
            user_id=actor.id,
            details={
                "transaction_ref": tx.transaction_ref,
                "amount": str(tx.amount),
                "type": tx.transaction_type,
                "status": tx.status,
                "risk_score": prediction.risk_score,
                "risk_category": prediction.risk_category,
            },
            ip_address=ip_address,
        )
        self.db.commit()

        stream_service.publish_sync(
            "transaction_created",
            {
                "id": str(tx.id),
                "transaction_ref": tx.transaction_ref,
                "customer_name": customer.full_name,
                "amount": float(tx.amount),
                "currency": tx.currency,
                "transaction_type": tx.transaction_type,
                "merchant": tx.merchant,
                "location_city": tx.location_city,
                "location_country": tx.location_country,
                "status": tx.status,
                "risk_score": prediction.risk_score,
                "risk_category": prediction.risk_category,
                "timestamp": tx.timestamp.isoformat(),
            },
        )

        return self.get_transaction_detail(tx.id)

    def simulate_transaction(
        self,
        req: TransactionSimulateRequest,
        actor: User,
        ip_address: str = "127.0.0.1",
    ) -> TransactionDetailOut:
        customers = (
            self.db.query(Customer)
            .filter(Customer.account_status == "active")
            .all()
        )
        if req.customer_id:
            customers = [c for c in customers if c.id == req.customer_id]
        if not customers:
            raise NotFoundError("No active customers available for simulation")

        chosen_customer = random.choice(customers)
        active_accounts = [a for a in chosen_customer.accounts if a.status == "active"]
        if not active_accounts:
            raise DomainError("Selected customer has no active bank accounts")
        chosen_account = random.choice(active_accounts)

        mode = req.profile
        if mode == "random":
            mode = "suspicious" if random.random() < 0.35 else "legitimate"

        if mode == "suspicious":
            suspicious_scenarios = [
                ("Global Crypto Exchange", "crypto", "NG", "Lagos", 6.5244, 3.3792, "Unknown Android/Tor", "185.220.101.44", "bank_transfer"),
                ("Zurich Bullion Vault", "luxury_goods", "CH", "Zurich", 47.3769, 8.5417, "Linux Headless Firefox", "91.214.124.19", "card_payment"),
                ("Macau VIP Gaming", "gambling", "MO", "Macau", 22.1987, 113.5439, "iOS 18 Unknown Device", "103.44.18.202", "card_payment"),
                ("Offshore Wire Clearing", "wire_transfer", "CY", "Limassol", 34.7071, 33.0226, "Windows Chrome/131 Incognito", "194.87.139.11", "bank_transfer"),
            ]
            merchant, mcc, country, city, lat, lon, device, ip, tx_type = random.choice(suspicious_scenarios)
            max_possible = max(float(chosen_account.current_balance) * 0.85, 6500.0)
            amount = Decimal(str(round(random.uniform(5500.0, min(max_possible, 28000.0)), 2)))
            if chosen_account.current_balance < amount:
                chosen_account.current_balance = amount + Decimal("2500.00")
            simulate_failure = random.random() < 0.15
        else:
            legit_scenarios = [
                ("Whole Foods Market", "groceries", "US", "New York", 40.7128, -74.0060, "Apple Pay iPhone 16", "198.51.100.24", "card_payment"),
                ("Delta Air Lines", "travel", "US", "Atlanta", 33.7490, -84.3880, "Web Banking Chrome/130", "198.51.100.88", "card_payment"),
                ("Payroll Direct Credit", "income", "US", "Chicago", 41.8781, -87.6298, "ACH Clearing Network", "192.0.2.15", "deposit"),
                ("ConEdison Utilities", "utilities", "US", "New York", 40.7306, -73.9352, "Web Banking Chrome/130", "198.51.100.24", "bank_transfer"),
            ]
            merchant, mcc, country, city, lat, lon, device, ip, tx_type = random.choice(legit_scenarios)
            amount = Decimal(str(round(random.uniform(24.0, 420.0), 2)))
            if tx_type != "deposit" and chosen_account.current_balance < amount:
                tx_type = "deposit"
            simulate_failure = False

        payload = TransactionCreate(
            customer_id=chosen_customer.id,
            account_id=chosen_account.id,
            amount=amount,
            currency=chosen_account.currency,
            transaction_type=tx_type,
            merchant=merchant,
            merchant_category=mcc,
            location_country=country,
            location_city=city,
            latitude=lat,
            longitude=lon,
            device_info=device,
            ip_address=ip,
            simulate_failure=simulate_failure,
        )
        return self.create_transaction(payload, actor=actor, ip_address=ip_address)

    def get_transaction_detail(self, tx_id: uuid.UUID) -> TransactionDetailOut:
        tx = self.repo.get_by_id(tx_id)
        if not tx:
            raise NotFoundError("Transaction not found")
        return self._to_detail(tx)

    @staticmethod
    def to_list_item(tx: Transaction) -> TransactionListItem:
        pred = tx.fraud_prediction
        return TransactionListItem(
            id=tx.id,
            transaction_ref=tx.transaction_ref,
            customer_id=tx.customer_id,
            customer_name=tx.customer.full_name if tx.customer else None,
            account_id=tx.account_id,
            account_number=tx.account.account_number if tx.account else None,
            amount=tx.amount,
            currency=tx.currency,
            transaction_type=tx.transaction_type,
            merchant=tx.merchant,
            merchant_category=tx.merchant_category,
            location_country=tx.location_country,
            location_city=tx.location_city,
            device_info=tx.device_info,
            ip_address=tx.ip_address,
            status=tx.status,
            timestamp=tx.timestamp,
            risk_score=pred.risk_score if pred else None,
            risk_category=pred.risk_category if pred else None,
            fraud_probability=pred.fraud_probability if pred else None,
        )

    def _to_detail(self, tx: Transaction) -> TransactionDetailOut:
        pred_out = None
        if tx.fraud_prediction:
            fp = tx.fraud_prediction
            pred_out = FraudPredictionOut(
                id=fp.id,
                transaction_id=fp.transaction_id,
                model_version_id=fp.model_version_id,
                model_version_label=fp.model_version.version if fp.model_version else None,
                fraud_probability=fp.fraud_probability,
                anomaly_score=fp.anomaly_score,
                rule_score=fp.rule_score,
                risk_score=fp.risk_score,
                risk_category=fp.risk_category,
                detection_reasons=fp.detection_reasons,
                feature_snapshot=fp.feature_snapshot,
                predicted_at=fp.predicted_at,
            )

        inv = tx.investigation
        return TransactionDetailOut(
            transaction=self.to_list_item(tx),
            latitude=tx.latitude,
            longitude=tx.longitude,
            fraud_prediction=pred_out,
            investigation_id=inv.id if inv else None,
            investigation_case_number=inv.case_number if inv else None,
            investigation_status=inv.status if inv else None,
        )
