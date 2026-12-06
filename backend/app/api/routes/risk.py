
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.core.dependencies import require_roles
from app.models.user import User
from app.agents.vendor_risk_agent import analyze_vendor


router = APIRouter(
    prefix="/api/v1/risk",
    tags=["Risk Analysis"]
)


@router.get("/vendors/{vendor_id}")
def get_vendor_risk(
    vendor_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "finance_reviewer", "viewer")),
):
    """
    Analyze a vendor's invoice history
    and return its explainable risk assessment.
    """

    result = analyze_vendor(
        db=db,
        vendor_id=vendor_id
    )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Vendor not found."
        )

    return {
        "message": "Vendor risk analysis completed successfully.",
        "analysis": result
    }

