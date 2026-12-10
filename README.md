# FraudShield — Intelligent Banking Fraud Detection & Transaction Monitoring Platform

FraudShield is an enterprise-grade banking fraud surveillance, transaction monitoring, and analyst investigation platform built as a **FastAPI modular monolith** backed by **PostgreSQL (with SQLAlchemy 2.0 connection pooling)**, **Scikit-Learn / Imbalanced-Learn ML pipelines**, and a **React + TypeScript + Tailwind CSS + Recharts** dashboard.

---

## Key Capabilities

- **Modular Monolith Backend (FastAPI Only)**: Unified REST API, OpenAPI/Swagger (`/docs`), OAuth2/JWT auth with refresh token rotation, RBAC (`admin`, `fraud_analyst`, `viewer`), background SSE streaming, and internal Python ML inference.
- **PostgreSQL Connection Pooling**: Configured via SQLAlchemy 2.0 `QueuePool` (`pool_size=10`, `max_overflow=20`, `pool_timeout=30`, `pool_recycle=1800`, `pool_pre_ping=True`) with live telemetry exposed at `/api/v1/health`.
- **Hybrid Explainable Fraud Detection Engine**:
  - **Configurable Rules**: Large amounts, 1h burst velocity, unusual geographic distance/foreign jurisdiction, 24h abnormal frequency, spending-pattern spike ratio, and repeated failed attempts.
  - **Machine Learning Ensemble**: Unsupervised **Isolation Forest** anomaly detector + **SMOTE-balanced Random Forest** classifier persisted via **Joblib**.
  - **Explainability (0–100 Risk Score)**: Returns `fraud_probability`, `anomaly_score`, `rule_score`, `risk_score`, `risk_category` (`low`, `medium`, `high`, `critical`), human-readable `detection_reasons`, and `model_version`. High-risk transactions are flagged for analyst investigation rather than auto-convicted.
- **Analyst Investigation Workbench**: Risk-prioritized queue, analyst assignment, case status state machine (`open`, `under_investigation`, `confirmed_fraud`, `false_positive`, `resolved`), resolution summaries, notes timeline, and full audit trail.
- **Real-Time Monitoring (SSE)**: Live Server-Sent Events (`/api/v1/stream/events`) pushing newly scored transactions, high-risk alerts, and investigation updates into the React dashboard.
- **SQL Business Analytics**: Executive KPIs, rolling time-series trends, geographic/channel distributions, and merchant risk rankings built with SQL JOINs, CTEs, and window functions (`RANK() OVER`, `AVG() OVER`).

---

## Sample Local Development Credentials

Seeded automatically by `backend/scripts/seed_db.py`:

| Role | Email | Password | Permissions |
| :--- | :--- | :--- | :--- |
| **Administrator** | `admin@fraudshield.bank` | `Admin@FraudShield2026` | Full platform admin, user provisioning, rule thresholds, ML retraining |
| **Fraud Analyst** | `analyst@fraudshield.bank` | `Analyst@FraudShield2026` | Investigations, alerts, customers/accounts, transactions, audit logs |
| **Viewer** | `viewer@fraudshield.bank` | `Viewer@FraudShield2026` | Read-only dashboards, analytics, transactions, and ML metrics |

> **Note on ML Evaluation Data:** Model metrics (`Precision`, `Recall`, `F1`, `ROC-AUC`, `Confusion Matrix`, `Precision-Recall Curve`) are evaluated on a stratified holdout split of **realistic synthetic banking transaction data** and do not represent live institutional banking performance.

---

## Architecture & Specifications

Full system architecture diagram, PostgreSQL ER diagram, folder structure, API specification, UI page map, and phased roadmap are documented in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

---

## Quick Start (Docker Compose — PostgreSQL + FastAPI + React)

1. Copy environment template:
   ```bash
   cp .env.example .env
   ```
2. Start PostgreSQL 16, FastAPI backend (runs Alembic migrations + seeds data automatically), and Nginx/React frontend:
   ```bash
   docker compose up --build
   ```
3. Access the platform:
   - **Frontend UI**: http://localhost:3000
   - **Swagger API Docs**: http://localhost:8000/docs
   - **ReDoc**: http://localhost:8000/redoc

---

## Local Development Setup (Without Docker)

### 1. Backend (FastAPI + Alembic + ML Pipeline)

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate  |  Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt

# Configure PostgreSQL (or SQLite fallback for local testing) in ../.env
# Example PostgreSQL DSN:
# DATABASE_URL=postgresql+psycopg://fraudshield:fraudshield_dev_pass@localhost:5432/fraudshield

# Run database migrations
alembic upgrade head

# Seed roles, users, ML ensemble (.joblib), customers, accounts & transactions
python scripts/seed_db.py

# Start FastAPI server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 2. Frontend (React + TypeScript + Vite)

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 in your browser.

---

## Running Automated Tests

```bash
# Backend Pytest suite (Auth, RBAC, Customers, Transactions, ML, Investigations, SQL Analytics)
cd backend
pytest -v

# Frontend React Testing Library + TypeScript & Vite build check
cd frontend
npm run test
npm run build
```

---

## Database Migration Commands

```bash
cd backend
# Apply latest migrations
alembic upgrade head

# Generate a new autogenerated migration after model changes
alembic revision --autogenerate -m "describe_change"
```
