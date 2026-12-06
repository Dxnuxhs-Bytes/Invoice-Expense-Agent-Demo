from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.core.dependencies import require_roles
from app.models.user import User
from app.agents.risk_scoring_agent import analyze_combined_invoice_risk


router = APIRouter(
    prefix="/api/v1/risk-scoring",
    tags=["Combined Risk Scoring"]
)


@router.get("/invoices/{invoice_id}")
def get_combined_invoice_risk(
    invoice_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "finance_reviewer", "viewer")),
):
    try:
        result = analyze_combined_invoice_risk(
            db=db,
            invoice_id=invoice_id
        )

        if result is None:
            raise HTTPException(
                status_code=404,
                detail="Invoice not found."
            )

        return {
            "message": "Combined invoice risk analysis completed successfully.",
            "analysis": result
        }

    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error)
        )
