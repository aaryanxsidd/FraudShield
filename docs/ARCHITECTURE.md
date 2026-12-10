# FraudShield — System Architecture & Technical Specification

> **Enterprise Banking Fraud Detection & Transaction Monitoring Platform**
> Modular Monolith built with **FastAPI**, **PostgreSQL**, **SQLAlchemy 2.0**, **Scikit-Learn**, and **React + TypeScript + Tailwind CSS**.

---

## 1. System Architecture

FraudShield uses a **Modular Monolith** architecture. All domain, persistence, analytics, real-time streaming, and machine learning inference modules reside within a single cohesive FastAPI backend, communicating with PostgreSQL over a pooled SQLAlchemy 2.0 connection pool and serving a single-page React/TypeScript application.

```mermaid
flowchart TB
    subgraph Client["Frontend SPA (React 18 + TypeScript + Vite + Tailwind + Recharts)"]
        UI["12 Enterprise Views\n(Login, Executive Dashboard, Live Monitor,\nInvestigations, Customers, Analytics, ML Perf, Admin)"]
        AuthClient["Axios Interceptors\n(JWT Access + Refresh Rotation)"]
        SSEClient["EventSource / SSE Client\n(Real-Time Transactions & Alerts)"]
    end

    subgraph API["FastAPI Modular Monolith (Python 3.12+ / Uvicorn)"]
        Middleware["Security & Observability Middleware\n(CORS, Sliding-Window Rate Limiter,\nStructured JSON Logging, Request ID)"]
        Routes["API v1 Routers\n(/auth, /users, /customers, /accounts,\n/transactions, /fraud, /investigations,\n/alerts, /analytics, /ml, /stream, /audit, /settings)"]
        AuthSvc["Auth & RBAC Service\n(JWT HS256, OAuth2 Password Flow,\nRefresh Tokens, PBKDF2/Bcrypt)"]
        TxSvc["Transaction & Account Service\n(ACID Ledger Updates, Rule + ML Trigger)"]
        FraudEngine["Hybrid Fraud Detection Engine\n(Configurable Rules + ML Ensemble\n+ Explainable Reason Codes)"]
        InvSvc["Investigation & Alert Workflow\n(Priority Queue, Case Lifecycle,\nNotes, Audit Trail)"]
        AnalyticsSvc["SQL Analytics Engine\n(CTEs, Window Functions, Ranking,\nTime-Series Aggregations)"]
        StreamBus["In-Process Async Event Bus\n(asyncio.Queue Pub/Sub for SSE\n& BackgroundTasks)"]
    end

    subgraph ML["Internal ML Pipeline (Pandas, NumPy, Scikit-Learn, Imbalanced-Learn, Joblib)"]
        Feat["Feature Engineering\n(Velocity, Z-Score Spend Deviation,\nGeo Anomaly, Failed Attempts, Time Cyclical)"]
        Models["Ensemble Models (.joblib)\n1. Isolation Forest (Anomaly)\n2. Random Forest + SMOTE (Supervised)"]
        Eval["Evaluation Suite\n(Precision, Recall, F1, ROC-AUC,\nPR-Curve, Confusion Matrix)"]
    end

    subgraph DB["PostgreSQL 16 (SQLAlchemy 2.0 Connection Pool)"]
        Pool["QueuePool\n(pool_size=10, max_overflow=20,\npool_timeout=30, pool_recycle=1800, pre_ping=True)"]
        Tables[("Normalized Schema\nusers, roles, refresh_tokens,\ncustomers, accounts, transactions,\nfraud_predictions, alerts,\ninvestigations, investigation_notes,\naudit_logs, model_versions, fraud_rules")]
    end

    UI --> AuthClient --> Middleware --> Routes
    UI --> SSEClient --> Middleware
    Routes --> AuthSvc
    Routes --> TxSvc
    Routes --> InvSvc
    Routes --> AnalyticsSvc
    TxSvc --> FraudEngine
    FraudEngine --> Feat --> Models
    Models --> Eval
    TxSvc --> StreamBus
    InvSvc --> StreamBus
    StreamBus --> SSEClient
    AuthSvc & TxSvc & InvSvc & AnalyticsSvc & FraudEngine --> Pool --> Tables
```

### Key Architectural Principles
1. **Single Backend Framework**: FastAPI serves REST, OpenAPI/Swagger (`/docs`, `/redoc`), and real-time Server-Sent Events (`/api/v1/stream/events`).
2. **Database Connection Pooling**: SQLAlchemy 2.0 `QueuePool` (`pool_size=10`, `max_overflow=20`, `pool_pre_ping=True`, `pool_recycle=1800`) manages PostgreSQL connections cleanly across concurrent requests and background tasks.
3. **Separation of Concerns**:
   - `routes/` handle HTTP parsing, auth dependencies, and Pydantic serialization only.
   - `services/` encapsulate domain workflows, ACID transactions, and audit logging.
   - `repositories/` encapsulate SQLAlchemy queries.
   - `ml/` isolates preprocessing, feature engineering, training, evaluation, and Joblib inference from API handlers.
4. **Explainable Hybrid Fraud Scoring**: Rules + Isolation Forest anomaly score + Random Forest probability combine into a 0–100 risk score, risk category (`low`, `medium`, `high`, `critical`), human-readable `detection_reasons`, and `model_version`. High/critical transactions generate alerts & investigation queue entries without automatically condemning legitimate customers.

---

## 2. Database ER Diagram

```mermaid
erDiagram
    roles ||--o{ users : "assigned to"
    users ||--o{ refresh_tokens : "owns"
    users ||--o{ investigations : "assigned_analyst"
    users ||--o{ investigation_notes : "authors"
    users ||--o{ audit_logs : "performs"

    customers ||--o{ accounts : "holds"
    customers ||--o{ transactions : "initiates"
    accounts ||--o{ transactions : "debited/credited"

    transactions ||--o| fraud_predictions : "scored by"
    transactions ||--o{ alerts : "triggers"
    transactions ||--o| investigations : "escalated to"

    model_versions ||--o{ fraud_predictions : "produces"
    fraud_predictions ||--o{ alerts : "generates"
    investigations ||--o{ investigation_notes : "contains"

    roles {
        int id PK
        string name UK "admin | fraud_analyst | viewer"
        string description
        json permissions
        datetime created_at
    }

    users {
        uuid id PK
        string email UK
        string full_name
        string hashed_password
        int role_id FK
        bool is_active
        datetime last_login_at
        datetime created_at
        datetime updated_at
    }

    refresh_tokens {
        uuid id PK
        uuid user_id FK
        string token_hash UK
        datetime expires_at
        bool revoked
        datetime created_at
    }

    customers {
        uuid id PK
        string customer_code UK
        string full_name
        string email UK
        string phone
        string address
        string risk_category "low | medium | high | critical"
        string account_status "active | suspended | closed"
        datetime registration_date
        datetime updated_at
    }

    accounts {
        uuid id PK
        uuid customer_id FK
        string account_number UK
        string account_type "checking | savings | credit | business"
        numeric current_balance
        string currency
        string status "active | frozen | closed"
        datetime created_at
        datetime updated_at
    }

    transactions {
        uuid id PK
        string transaction_ref UK
        uuid customer_id FK
        uuid account_id FK
        numeric amount
        string currency
        string transaction_type "deposit | withdrawal | bank_transfer | card_payment"
        string merchant
        string merchant_category
        string location_country
        string location_city
        numeric latitude
        numeric longitude
        string device_info
        string ip_address
        string status "completed | pending | failed | flagged | blocked"
        datetime timestamp
        datetime created_at
    }

    model_versions {
        uuid id PK
        string version UK
        string algorithm_summary
        bool is_active
        json metrics "accuracy, precision, recall, f1, roc_auc, confusion_matrix, pr_curve"
        json feature_importances
        string artifact_path
        int training_samples
        string data_source_note
        datetime trained_at
    }

    fraud_predictions {
        uuid id PK
        uuid transaction_id FK,UK
        uuid model_version_id FK
        float fraud_probability
        float anomaly_score
        float rule_score
        float risk_score "0-100"
        string risk_category "low | medium | high | critical"
        json detection_reasons
        json feature_snapshot
        datetime predicted_at
    }

    alerts {
        uuid id PK
        uuid transaction_id FK
        uuid fraud_prediction_id FK
        string severity "medium | high | critical"
        string status "unread | acknowledged | dismissed | escalated"
        string title
        string description
        datetime created_at
        datetime acknowledged_at
    }

    investigations {
        uuid id PK
        string case_number UK
        uuid transaction_id FK,UK
        uuid assigned_analyst_id FK
        string status "open | under_investigation | confirmed_fraud | false_positive | resolved"
        string priority "low | medium | high | critical"
        float risk_score
        string resolution_summary
        datetime opened_at
        datetime updated_at
        datetime resolved_at
    }

    investigation_notes {
        uuid id PK
        uuid investigation_id FK
        uuid author_id FK
        string note_type "comment | status_change | assignment | evidence"
        text content
        datetime created_at
    }

    audit_logs {
        uuid id PK
        uuid user_id FK
        string action
        string entity_type
        string entity_id
        json details
        string ip_address
        datetime created_at
    }

    fraud_rules {
        uuid id PK
        string rule_key UK
        string name
        string description
        bool is_enabled
        float threshold_value
        float weight
        json config
        datetime updated_at
    }
```

---

## 3. Folder Structure

```text
c:\Projects\
├── .github/
│   └── workflows/
│       └── ci.yml                       # Backend pytest + Frontend vitest/tsc/build CI
├── docs/
│   ├── ARCHITECTURE.md                  # Architecture, ER Diagram, Specs, Roadmap
│   └── screenshots/                     # Verified UI screenshots
├── backend/
│   ├── alembic/
│   │   ├── env.py
│   │   ├── script.py.mako
│   │   └── versions/
│   │       └── 0001_initial_schema.py   # Full normalized Postgres/SQLAlchemy migration
│   ├── alembic.ini
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── pytest.ini
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                      # FastAPI app, lifespan, middleware, routers
│   │   ├── core/
│   │   │   ├── config.py                # Pydantic Settings (env vars, pool, JWT, CORS)
│   │   │   ├── security.py              # JWT encode/decode, PBKDF2-SHA256 hashing, RBAC deps
│   │   │   ├── logging.py               # Structured JSON logging
│   │   │   ├── rate_limit.py            # In-memory sliding-window API rate limiter
│   │   │   └── exceptions.py            # Custom domain exceptions & global handlers
│   │   ├── database/
│   │   │   ├── session.py               # Engine, QueuePool configuration, SessionLocal
│   │   │   └── base.py                  # SQLAlchemy 2.0 DeclarativeBase
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── user.py                  # Role, User, RefreshToken
│   │   │   ├── customer.py              # Customer, Account
│   │   │   ├── transaction.py           # Transaction
│   │   │   ├── fraud.py                 # ModelVersion, FraudPrediction, FraudRule, Alert
│   │   │   ├── investigation.py         # Investigation, InvestigationNote
│   │   │   └── audit.py                 # AuditLog
│   │   ├── schemas/
│   │   │   ├── common.py                # Pagination, MessageResponse
│   │   │   ├── auth.py                  # Login, Register, TokenPair, Refresh, UserOut
│   │   │   ├── customer.py              # Customer CRUD, Account CRUD, Summary
│   │   │   ├── transaction.py           # Transaction Create, Filter, Detail w/ Prediction
│   │   │   ├── fraud.py                 # PredictionOut, RuleUpdate, AlertOut, ScoreRequest
│   │   │   ├── investigation.py         # InvestigationOut, StatusUpdate, Assign, NoteCreate
│   │   │   ├── analytics.py             # KPIs, Trends, Geo, Merchant, Risk Segmentation
│   │   │   ├── ml.py                    # ModelMetrics, TrainResponse, EvaluationData
│   │   │   └── audit.py                 # AuditLogOut
│   │   ├── repositories/
│   │   │   ├── user_repo.py
│   │   │   ├── customer_repo.py
│   │   │   ├── transaction_repo.py
│   │   │   ├── fraud_repo.py
│   │   │   └── investigation_repo.py
│   │   ├── services/
│   │   │   ├── auth_service.py
│   │   │   ├── user_service.py
│   │   │   ├── customer_service.py
│   │   │   ├── transaction_service.py
│   │   │   ├── rule_engine.py           # Configurable rule-based fraud checks
│   │   │   ├── fraud_service.py         # Hybrid Rule + ML scoring & explainability
│   │   │   ├── investigation_service.py # Queue, workflow, notes, audit logging
│   │   │   ├── stream_service.py        # Async SSE event broadcaster
│   │   │   ├── audit_service.py
│   │   │   └── seed_service.py          # Synthetic banking customers, accounts, transactions
│   │   ├── ml/
│   │   │   ├── artifacts/               # Saved .joblib ensemble bundles
│   │   │   ├── preprocessing/
│   │   │   │   └── synthetic_data.py    # Realistic banking fraud dataset generator
│   │   │   ├── features/
│   │   │   │   └── feature_engineer.py  # Velocity, geo-distance, spend ratio, cyclical time
│   │   │   ├── training/
│   │   │   │   └── trainer.py           # IsolationForest + SMOTE + RandomForest + Joblib
│   │   │   ├── inference/
│   │   │   │   └── predictor.py         # Thread-safe cached model loader & scorer
│   │   │   └── evaluation/
│   │   │       └── evaluator.py         # Precision, Recall, F1, ROC-AUC, PR curve, CM
│   │   ├── analytics/
│   │   │   └── sql_analytics.py         # PostgreSQL/SQL CTEs, Window Functions, Joins
│   │   ├── api/
│   │   │   └── v1/
│   │   │       ├── router.py
│   │   │       └── routes/
│   │   │           ├── health.py
│   │   │           ├── auth.py
│   │   │           ├── users.py
│   │   │           ├── customers.py
│   │   │           ├── accounts.py
│   │   │           ├── transactions.py
│   │   │           ├── fraud.py
│   │   │           ├── investigations.py
│   │   │           ├── alerts.py
│   │   │           ├── analytics.py
│   │   │           ├── ml.py
│   │   │           ├── stream.py
│   │   │           └── audit.py
│   │   └── utils/
│   │       └── geo.py                   # Haversine distance for geographic velocity checks
│   ├── scripts/
│   │   └── seed_db.py                   # CLI entrypoint to seed schema, ML model & data
│   └── tests/
│       ├── conftest.py
│       ├── test_auth.py
│       ├── test_customers_accounts.py
│       ├── test_transactions.py
│       ├── test_fraud_ml.py
│       ├── test_investigations.py
│       └── test_analytics_audit.py
├── frontend/
│   ├── Dockerfile
│   ├── nginx.conf
│   ├── package.json
│   ├── tsconfig.json
│   ├── vite.config.ts
│   ├── tailwind.config.js
│   ├── postcss.config.js
│   ├── index.html
│   └── src/
│       ├── main.tsx
│       ├── App.tsx
│       ├── index.css
│       ├── types/                       # Shared TypeScript domain interfaces
│       ├── api/                         # Axios client + token refresh + domain modules
│       ├── context/                     # AuthContext, StreamContext (SSE)
│       ├── components/                  # Layout, Sidebar, Topbar, Badges, Tables, Charts
│       └── pages/                       # 12 enterprise pages
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
```

---

## 4. API Endpoint Specification (Base Path: `/api/v1`)

| Module | Method | Endpoint | Roles Allowed | Description |
| :--- | :--- | :--- | :--- | :--- |
| **Health** | `GET` | `/health` | Public | DB connectivity, pool status, active ML model status |
| **Auth** | `POST` | `/auth/register` | Public (Viewer default) / Admin | Register new user |
| **Auth** | `POST` | `/auth/login` | Public | OAuth2/JSON login returning access + refresh tokens |
| **Auth** | `POST` | `/auth/refresh` | Public (Valid Refresh Token) | Rotate refresh token and issue new access token |
| **Auth** | `POST` | `/auth/logout` | Authenticated | Revoke refresh token and record audit log |
| **Auth** | `GET` | `/auth/me` | Authenticated | Current user profile & permissions |
| **Users** | `GET` | `/users` | Admin, Fraud Analyst (list analysts) | Paginated user list |
| **Users** | `POST` | `/users` | Admin | Create user with assigned role |
| **Users** | `PATCH` | `/users/{user_id}` | Admin | Update user role or active status |
| **Customers** | `GET` | `/customers` | All authenticated | Search, filter by risk/status, paginate |
| **Customers** | `POST` | `/customers` | Admin, Fraud Analyst | Create customer profile |
| **Customers** | `GET` | `/customers/{id}` | All authenticated | Customer profile + accounts + risk summary |
| **Customers** | `PATCH` | `/customers/{id}` | Admin, Fraud Analyst | Update customer details / risk category |
| **Customers** | `GET` | `/customers/{id}/transactions` | All authenticated | Customer transaction history |
| **Accounts** | `POST` | `/accounts` | Admin, Fraud Analyst | Open account for customer |
| **Accounts** | `PATCH` | `/accounts/{id}` | Admin, Fraud Analyst | Update account status (`active`/`frozen`/`closed`) |
| **Accounts** | `GET` | `/accounts/{id}/transactions` | All authenticated | Account ledger & history |
| **Transactions** | `GET` | `/transactions` | All authenticated | Search, multi-filter (type, status, risk, amount, dates), sort, paginate |
| **Transactions** | `POST` | `/transactions` | Admin, Fraud Analyst | Create & score transaction atomically, update balance, broadcast SSE |
| **Transactions** | `POST` | `/transactions/simulate` | Admin, Fraud Analyst | Simulate realistic legitimate or suspicious live transaction |
| **Transactions** | `GET` | `/transactions/{id}` | All authenticated | Full transaction detail, ML prediction, explanation, investigation |
| **Fraud** | `GET` | `/fraud/rules` | All authenticated | List configurable rule thresholds & weights |
| **Fraud** | `PATCH` | `/fraud/rules/{rule_id}` | Admin | Update rule threshold, weight, or enabled status |
| **Alerts** | `GET` | `/alerts` | All authenticated | Filterable alert feed |
| **Alerts** | `PATCH` | `/alerts/{id}` | Admin, Fraud Analyst | Acknowledge, dismiss, or escalate alert |
| **Investigations** | `GET` | `/investigations` | All authenticated | Prioritized suspicious queue (status, priority, analyst, sort, paginate) |
| **Investigations** | `GET` | `/investigations/{id}` | All authenticated | Case detail, transaction, prediction, customer history, notes timeline |
| **Investigations** | `PATCH` | `/investigations/{id}/assign` | Admin, Fraud Analyst | Assign analyst |
| **Investigations** | `PATCH` | `/investigations/{id}/status` | Admin, Fraud Analyst | Transition case status (`open` -> `under_investigation` -> `confirmed_fraud`/`false_positive`/`resolved`) |
| **Investigations** | `POST` | `/investigations/{id}/notes` | Admin, Fraud Analyst | Add investigation note |
| **Analytics** | `GET` | `/analytics/overview` | All authenticated | Executive KPIs (volume, value, fraud rate, false-positive rate, losses) |
| **Analytics** | `GET` | `/analytics/trends` | All authenticated | Time-series volume & fraud rate (SQL CTE + window moving avg) |
| **Analytics** | `GET` | `/analytics/distribution` | All authenticated | Breakdown by transaction type, geo country/city, risk tier |
| **Analytics** | `GET` | `/analytics/merchants` | All authenticated | Top risky merchants ranked with SQL `RANK()` window functions |
| **Analytics** | `GET` | `/analytics/customers-risk` | All authenticated | Customer risk segmentation & spend anomalies |
| **ML** | `GET` | `/ml/models` | All authenticated | List trained model versions & active version |
| **ML** | `GET` | `/ml/metrics` | All authenticated | Evaluation metrics (Accuracy, Precision, Recall, F1, ROC-AUC, CM, PR Curve) |
| **ML** | `POST` | `/ml/train` | Admin | Retrain Isolation Forest + Random Forest pipeline on synthetic dataset |
| **Stream** | `GET` | `/stream/events` | Authenticated (token query or header) | SSE stream for live transactions, alerts, investigation updates |
| **Audit** | `GET` | `/audit` | Admin, Fraud Analyst | Filterable audit trail |

---

## 5. UI Page Structure (12 Pages)

1. **Login (`/login`)**: Enterprise authentication screen with demo role quick-fill credentials (Admin, Fraud Analyst, Viewer) and validation.
2. **Executive Dashboard (`/`)**: Live KPI cards, fraud trend area chart, risk distribution donut, recent critical alerts, live SSE activity ticker, and one-click transaction simulator.
3. **Transaction Monitoring (`/transactions`)**: Live stream banner + full search, filters (type, status, risk category, date range, min/max amount), sortable paginated table, and "Create / Simulate Transaction" drawer.
4. **Transaction Details (`/transactions/:id`)**: Risk gauge (0–100), ML probability vs. Anomaly score vs. Rule score breakdown, explainable detection reasons, feature snapshot, device/IP/geo metadata, and direct link to Investigation Case.
5. **Fraud Investigation (`/investigations` & `/investigations/:id`)**: Priority queue sorted by risk score, case assignment, status transition workflow (`Open`, `Under Investigation`, `Confirmed Fraud`, `False Positive`, `Resolved`), customer historical context, and chronological investigation notes timeline.
6. **Customer Management (`/customers`)**: Searchable directory with risk category and status filters, create customer modal, and account count/exposure columns.
7. **Customer Profile (`/customers/:id`)**: Customer KYC/risk card, linked accounts management (open account, freeze/unfreeze), and customer transaction history table.
8. **Analytics & Reports (`/analytics`)**: Date & category filters driving interactive Recharts visualizations powered by PostgreSQL CTE/window-function endpoints (geographic fraud, merchant ranking, transaction type breakdown, risk segmentation).
9. **ML Model Performance (`/ml-performance`)**: Explicit synthetic-data evaluation disclaimer, KPI metrics (Recall, Precision, F1, ROC-AUC, Accuracy), interactive Confusion Matrix, Precision-Recall Curve chart, feature importances bar chart, model version history, and Admin retrain trigger.
10. **User Management (`/users`)**: Admin-only panel to create users, switch roles (`Administrator`, `Fraud Analyst`, `Viewer`), and activate/deactivate accounts.
11. **Audit Logs (`/audit-logs`)**: Searchable, paginated immutable event ledger showing actor, action, target entity, metadata, IP, and timestamp.
12. **Settings (`/settings`)**: Configurable rule-based fraud thresholds/weights (Admin editable), system health & connection pool telemetry, and session info.

---

## 6. Development Roadmap

- **Phase 1 — Project Setup & Database Architecture**: Folder structure, config, SQLAlchemy 2.0 pooled engine, all 13 ORM models, Alembic initial migration.
- **Phase 2 — Authentication & Authorization**: Password hashing, JWT access/refresh lifecycle, RBAC dependencies, `/auth` and `/users` endpoints, unit tests.
- **Phase 3 — Customers, Accounts & Transactions**: Repositories, services, ACID balance updates, pagination/filtering, synthetic seed generator, tests.
- **Phase 4 — Fraud Detection & ML Integration**: Rule engine, feature engineering, Isolation Forest + SMOTE + Random Forest training/evaluation/Joblib persistence, explainable risk scoring, tests.
- **Phase 5 — Investigation, Alerts & Real-Time SSE**: Suspicious queue, status state machine, notes timeline, audit logging, async SSE stream, tests.
- **Phase 6 — Business Analytics**: SQL CTEs, window functions, rankings, time-series trends, geographic/merchant analytics, tests.
- **Phase 7 — Frontend Integration**: Vite + React + TS + Tailwind dark navy/slate fintech theme, Axios refresh interceptor, SSE live updates, all 12 functional pages, React Testing Library tests.
- **Phase 8 — Testing, Docker, CI/CD & Documentation**: End-to-end integration verification, live browser verification + screenshots, `Dockerfile`s, `docker-compose.yml`, `.github/workflows/ci.yml`, comprehensive `README.md`.
