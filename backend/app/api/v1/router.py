from fastapi import APIRouter

from app.api.v1.routes import (
    accounts,
    alerts,
    analytics,
    audit,
    auth,
    customers,
    fraud,
    health,
    investigations,
    ml,
    stream,
    transactions,
    users,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(customers.router)
api_router.include_router(accounts.router)
api_router.include_router(transactions.router)
api_router.include_router(fraud.router)
api_router.include_router(alerts.router)
api_router.include_router(investigations.router)
api_router.include_router(analytics.router)
api_router.include_router(ml.router)
api_router.include_router(stream.router)
api_router.include_router(audit.router)
