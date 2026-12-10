import random
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.customer import Account, Customer
from app.models.investigation import Investigation, InvestigationNote
from app.models.transaction import Transaction
from app.models.user import User
from app.services.audit_service import AuditService
from app.services.auth_service import ensure_default_roles
from app.services.fraud_service import FraudService
from app.services.rule_engine import ensure_default_rules

SEED_CUSTOMERS = [
    ("Elena Vance", "elena.vance@horizonmail.com", "+1-212-555-0141", "742 Lexington Ave, New York, NY", "low"),
    ("Marcus Thorne", "marcus.thorne@corpbank.io", "+1-415-555-0192", "550 Market St, San Francisco, CA", "medium"),
    ("Aisha Al-Mansoor", "aisha.mansoor@gulfventures.com", "+1-312-555-0118", "200 E Randolph St, Chicago, IL", "low"),
    ("Viktor Sokolov", "v.sokolov@easternlog.net", "+1-305-555-0163", "1450 Brickell Ave, Miami, FL", "high"),
    ("Sophia Chen", "sophia.chen@pacifictech.co", "+1-206-555-0174", "1201 Third Ave, Seattle, WA", "low"),
    ("Liam O'Connor", "liam.oconnor@atlanticfin.org", "+1-617-555-0129", "100 Federal St, Boston, MA", "low"),
    ("Nadia Kowalski", "nadia.k@eurofreight.eu", "+1-713-555-0185", "800 Capitol St, Houston, TX", "medium"),
    ("Carlos Mendoza", "carlos.mendoza@andescapital.com", "+1-512-555-0136", "301 Congress Ave, Austin, TX", "high"),
    ("Priya Nair", "priya.nair@meridianhealth.org", "+1-404-555-0158", "191 Peachtree St, Atlanta, GA", "low"),
    ("Henrik Lindqvist", "henrik.l@nordictrade.se", "+1-646-555-0199", "30 Hudson Yards, New York, NY", "critical"),
    ("Olivia Bennett", "olivia.bennett@summitretail.com", "+1-303-555-0144", "1700 Lincoln St, Denver, CO", "low"),
    ("Daniel Brooks", "daniel.brooks@metrobuild.us", "+1-214-555-0171", "2100 Ross Ave, Dallas, TX", "medium"),
    ("Fatima Zahra", "fatima.zahra@atlaspay.net", "+1-703-555-0112", "1850 Towers Crescent, Vienna, VA", "low"),
    ("Kenji Takahashi", "kenji.t@kuroda-robotics.jp", "+1-408-555-0188", "280 S First St, San Jose, CA", "medium"),
    ("Grace Sterling", "grace.sterling@sterlingtrust.co", "+1-215-555-0150", "1735 Market St, Philadelphia, PA", "low"),
    ("Roman Petrov", "roman.petrov@vertexholdings.io", "+1-917-555-0166", "450 Park Ave, New York, NY", "critical"),
]

LEGIT_MERCHANTS = [
    ("Whole Foods Market", "groceries", "US", "New York", 40.7128, -74.0060, "Apple Pay iPhone 16", "198.51.100.20"),
    ("Amazon Marketplace", "retail", "US", "Seattle", 47.6062, -122.3321, "Web Banking Chrome/130", "198.51.100.35"),
    ("Delta Air Lines", "travel", "US", "Atlanta", 33.7490, -84.3880, "Mobile App iOS/18", "198.51.100.41"),
    ("ConEdison Utilities", "utilities", "US", "New York", 40.7306, -73.9352, "ACH AutoPay Portal", "192.0.2.44"),
    ("Starbucks Coffee", "dining", "US", "San Francisco", 37.7749, -122.4194, "Apple Pay iPhone 16", "198.51.100.52"),
    ("Equinox Fitness", "wellness", "US", "Chicago", 41.8781, -87.6298, "Visa Contactless", "198.51.100.61"),
    ("B2B Payroll Clearing", "income", "US", "Boston", 42.3601, -71.0589, "Federal ACH Settlement", "192.0.2.10"),
]

SUSPICIOUS_MERCHANTS = [
    ("Global Crypto Exchange", "crypto", "NG", "Lagos", 6.5244, 3.3792, "Unknown Android/Tor", "185.220.101.44"),
    ("Offshore Wire Clearing", "wire_transfer", "CY", "Limassol", 34.7071, 33.0226, "Linux Headless Chrome", "194.87.139.11"),
    ("Zurich Bullion Vault", "luxury_goods", "CH", "Zurich", 47.3769, 8.5417, "Unrecognized Windows Edge", "91.214.124.19"),
    ("Macau VIP Gaming", "gambling", "MO", "Macau", 22.1987, 113.5439, "Spoofed iOS Device", "103.44.18.202"),
    ("Apex Electronics Bulk", "electronics", "GB", "London", 51.5072, -0.1276, "Proxy Firefox/129", "185.107.56.88"),
]


def seed_platform(db: Session, *, tx_count: int = 160) -> dict[str, int | str]:
    """Idempotently seed roles, demo users, ML model, rules, customers, accounts, and transactions."""
    roles = ensure_default_roles(db)
    ensure_default_rules(db)

    demo_users = [
        ("admin@fraudshield.bank", "Alexandra Sterling", "Admin@FraudShield2026", "admin"),
        ("analyst@fraudshield.bank", "Marcus Vance", "Analyst@FraudShield2026", "fraud_analyst"),
        ("analyst2@fraudshield.bank", "Maya Patel", "Analyst@FraudShield2026", "fraud_analyst"),
        ("viewer@fraudshield.bank", "David Mercer", "Viewer@FraudShield2026", "viewer"),
    ]
    users_by_email: dict[str, User] = {}
    for email, name, pw, role_key in demo_users:
        user = db.query(User).filter(User.email == email).first()
        if not user:
            user = User(
                email=email,
                full_name=name,
                hashed_password=hash_password(pw),
                role_id=roles[role_key].id,
                is_active=True,
            )
            db.add(user)
            db.flush()
        users_by_email[email] = user

    fraud_svc = FraudService(db)
    active_model = fraud_svc.ensure_active_model()

    existing_customers = db.query(func.count(Customer.id)).scalar() or 0
    if existing_customers > 0:
        db.commit()
        return {
            "status": "already_seeded",
            "customers": int(existing_customers),
            "model_version": active_model.version,
        }

    rng = random.Random(2026)
    customers: list[Customer] = []
    accounts_by_cust: dict[uuid.UUID, list[Account]] = {}

    for idx, (full_name, email, phone, addr, risk_cat) in enumerate(SEED_CUSTOMERS, start=1):
        cust = Customer(
            customer_code=f"CUST-{1000 + idx}",
            full_name=full_name,
            email=email,
            phone=phone,
            address=addr,
            risk_category=risk_cat,
            account_status="active",
            registration_date=datetime.now(timezone.utc) - timedelta(days=rng.randint(60, 720)),
        )
        db.add(cust)
        db.flush()
        customers.append(cust)

        cust_accounts: list[Account] = []
        acc_types = ["checking", "savings"] if idx % 2 == 0 else ["checking", "business"]
        for acc_idx, acc_type in enumerate(acc_types):
            bal = Decimal(str(round(rng.uniform(18000.0, 145000.0), 2)))
            acc = Account(
                customer_id=cust.id,
                account_number=f"FS-{4400 + idx}-{100 + acc_idx}",
                account_type=acc_type,
                current_balance=bal,
                currency="USD",
                status="active",
            )
            db.add(acc)
            db.flush()
            cust_accounts.append(acc)
        accounts_by_cust[cust.id] = cust_accounts

    now = datetime.now(timezone.utc)
    investigations_created: list[Investigation] = []

    for i in range(tx_count):
        cust = rng.choice(customers)
        acc = rng.choice(accounts_by_cust[cust.id])
        # Spread transactions across last 14 days chronologically
        days_ago = 14.0 * (1.0 - (i / max(tx_count, 1)))
        tx_time = now - timedelta(days=days_ago, minutes=rng.randint(0, 55))

        is_suspicious_seed = (
            (cust.risk_category in ("high", "critical") and rng.random() < 0.42)
            or (rng.random() < 0.14)
        )

        if is_suspicious_seed:
            merchant, mcc, country, city, lat, lon, device, ip = rng.choice(SUSPICIOUS_MERCHANTS)
            tx_type = rng.choice(["bank_transfer", "card_payment", "withdrawal"])
            amount = Decimal(str(round(rng.uniform(4800.0, 26500.0), 2)))
            status = "failed" if rng.random() < 0.18 else "completed"
            ctx_1h = rng.randint(2, 6)
            ctx_24h = ctx_1h + rng.randint(4, 10)
            ctx_failed = rng.randint(1, 3)
            ctx_avg = rng.uniform(180.0, 450.0)
        else:
            merchant, mcc, country, city, lat, lon, device, ip = rng.choice(LEGIT_MERCHANTS)
            tx_type = "deposit" if mcc == "income" else rng.choice(["card_payment", "bank_transfer", "withdrawal"])
            amount = Decimal(str(round(rng.uniform(22.0, 680.0), 2)))
            status = "completed"
            ctx_1h = 0
            ctx_24h = rng.randint(1, 3)
            ctx_failed = 0
            ctx_avg = float(amount) * rng.uniform(0.75, 1.3)

        tx = Transaction(
            transaction_ref=f"TXN-{tx_time.strftime('%y%m%d')}-{str(i + 1001).zfill(5)}",
            customer_id=cust.id,
            account_id=acc.id,
            amount=amount,
            currency="USD",
            transaction_type=tx_type,
            merchant=merchant,
            merchant_category=mcc,
            location_country=country,
            location_city=city,
            latitude=lat,
            longitude=lon,
            device_info=device,
            ip_address=ip,
            status=status,
            timestamp=tx_time,
        )
        db.add(tx)
        db.flush()

        behavioral_ctx = {
            "avg_amount": ctx_avg,
            "tx_count_1h": ctx_1h,
            "tx_count_24h": ctx_24h,
            "failed_tx_count_24h": ctx_failed,
            "last_tx": None,
            "known_devices": {"Apple Pay iPhone 16", "Web Banking Chrome/130"} if is_suspicious_seed else {device},
            "home_country": "US",
        }

        _pred, _alert, inv = fraud_svc.score_transaction(tx, behavioral_ctx, emit_events=False)
        if inv:
            investigations_created.append(inv)

    # Progress a subset of seeded investigations so analytics & queue show realistic states
    analysts = [users_by_email["analyst@fraudshield.bank"], users_by_email["analyst2@fraudshield.bank"]]
    for idx, inv in enumerate(investigations_created):
        if idx % 5 == 0:
            inv.status = "confirmed_fraud"
            inv.assigned_analyst_id = analysts[idx % 2].id
            inv.resolved_at = now - timedelta(hours=rng.randint(2, 48))
            inv.resolution_summary = "Verified unauthorized cross-border wire via device fingerprint mismatch; card/account secured."
            if inv.transaction:
                inv.transaction.status = "blocked"
            db.add(
                InvestigationNote(
                    investigation_id=inv.id,
                    author_id=analysts[idx % 2].id,
                    note_type="status_change",
                    content="Confirmed fraudulent activity after customer outreach.",
                )
            )
        elif idx % 5 == 1:
            inv.status = "false_positive"
            inv.assigned_analyst_id = analysts[idx % 2].id
            inv.resolved_at = now - timedelta(hours=rng.randint(1, 36))
            inv.resolution_summary = "Customer confirmed legitimate international travel purchase."
            if inv.transaction:
                inv.transaction.status = "completed"
            db.add(
                InvestigationNote(
                    investigation_id=inv.id,
                    author_id=analysts[idx % 2].id,
                    note_type="status_change",
                    content="Verified via out-of-band MFA challenge; marked false positive.",
                )
            )
        elif idx % 5 == 2:
            inv.status = "under_investigation"
            inv.assigned_analyst_id = analysts[idx % 2].id
            db.add(
                InvestigationNote(
                    investigation_id=inv.id,
                    author_id=analysts[idx % 2].id,
                    note_type="comment",
                    content="Reviewing IP ASN history and awaiting customer callback.",
                )
            )

    AuditService.log(
        db,
        action="SYSTEM_DATABASE_SEEDED",
        entity_type="system",
        entity_id="seed_v1",
        user_id=users_by_email["admin@fraudshield.bank"].id,
        details={"customers": len(customers), "transactions": tx_count, "model_version": active_model.version},
    )
    db.commit()

    return {
        "status": "seeded",
        "customers": len(customers),
        "transactions": tx_count,
        "investigations": len(investigations_created),
        "model_version": active_model.version,
    }
