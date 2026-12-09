# Load demo configuration before importing any existing app modules.
from demo_app.config import DEMO_FRONTEND_URL

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from demo_app.routes.auth import router as auth_router
from demo_app.routes.risk import router as risk_router
from demo_app.routes.summary import router as summary_router
from demo_app.routes.invoices import router as invoices_router
from demo_app.routes.vendors import router as vendors_router
from demo_app.routes.escalations import router as escalations_router


app = FastAPI(
    title="Invoice Expense Agent - Public Demo",
    version="1.0.0",
    description=(
        "Public, read-only demonstration using synthetic invoice data."
    ),
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[DEMO_FRONTEND_URL],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


app.include_router(auth_router)
app.include_router(risk_router)
app.include_router(summary_router)
app.include_router(invoices_router)
app.include_router(vendors_router)
app.include_router(escalations_router)


@app.get("/")
def home():
    return {
        "application": "Invoice Expense Agent Public Demo",
        "status": "success",
        "mode": "read-only",
        "data": "synthetic",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "Invoice Expense Agent Public Demo",
    }
