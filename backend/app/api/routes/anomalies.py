from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.core.dependencies import require_roles
from app.models.user import User
from app.agents.invoice_anomaly_agent import analyze_invoice_anomalies


router = APIRouter(
    prefix="/api/v1/anomalies",
    tags=["Invoice Anomaly Detection"]
)


@router.get("/invoices/{invoice_id}")
def get_invoice_anomalies(
    invoice_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "finance_reviewer", "viewer")),
):
    result = analyze_invoice_anomalies(
        db=db,
        invoice_id=invoice_id
    )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Invoice not found."
        )

    return {
        "message": "Invoice anomaly analysis completed successfully.",
        "analysis": result
    }
