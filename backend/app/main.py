from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.core.config import settings
from app.database.connection import engine

# API route imports
from app.api.routes.uploads import router as upload_router
from app.api.routes.extraction import router as extraction_router
from app.api.routes.invoices import router as invoice_router
from app.api.routes.vendors import router as vendor_router
from app.api.routes.risk import router as risk_router
from app.api.routes.anomalies import router as anomaly_router
from app.api.routes.combined_risk import router as combined_risk_router
from app.api.routes.audit_intelligence import router as audit_intelligence_router
from app.api.routes.policy_knowledge import router as policy_knowledge_router
from app.api.routes.invoice_workflow import router as invoice_workflow_router
from app.api.routes.auth import router as auth_router
from app.api.routes.users import router as users_router
from app.api.routes.escalations import router as escalations_router



# --------------------------------------------------
# FASTAPI APPLICATION
# --------------------------------------------------

app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description=(
        "AI-powered Invoice and Expense Processing Agent. "
        "Supports invoice uploads, AI extraction, "
        "PostgreSQL persistence and invoice retrieval."
    )
)


# --------------------------------------------------
# CORS CONFIGURATION
# --------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        settings.FRONTEND_URL,
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


# --------------------------------------------------
# API ROUTER REGISTRATION
# --------------------------------------------------

app.include_router(upload_router)

app.include_router(extraction_router)

app.include_router(invoice_router)

app.include_router(vendor_router)

app.include_router(risk_router)

app.include_router(anomaly_router)

app.include_router(combined_risk_router)

app.include_router(audit_intelligence_router)

app.include_router(policy_knowledge_router)

app.include_router(invoice_workflow_router)

app.include_router(auth_router)
app.include_router(users_router)
app.include_router(escalations_router)


# --------------------------------------------------
# ROOT ENDPOINT
# --------------------------------------------------

@app.get("/")
def home():

    return {
        "message": "Invoice Processing Agent API is running",
        "status": "success",
        "application": settings.APP_NAME,
        "version": "1.0.0"
    }


# --------------------------------------------------
# APPLICATION HEALTH CHECK
# --------------------------------------------------

@app.get("/health")
def health_check():

    return {
        "status": "healthy",
        "application": settings.APP_NAME
    }


# --------------------------------------------------
# DATABASE HEALTH CHECK
# --------------------------------------------------

@app.get("/health/database")
def database_health():

    try:

        with engine.connect() as connection:

            connection.execute(text("SELECT 1"))

        return {
            "status": "connected",
            "database": "PostgreSQL"
        }

    except Exception:

        return {
            "status": "disconnected",
            "database": "PostgreSQL",
            "message": "Unable to connect to the database."
        }


