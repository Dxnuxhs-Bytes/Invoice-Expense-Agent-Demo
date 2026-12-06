from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.core.dependencies import require_roles
from app.models.user import User
from app.agents.audit_intelligence_agent import analyze_audit_history


router = APIRouter(
    prefix="/api/v1/audit-intelligence",
    tags=["Audit Intelligence"]
)


@router.get("/summary")
def get_audit_intelligence_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "finance_reviewer", "viewer")),
):
    result = analyze_audit_history(db=db)

    return {
        "message": "Audit intelligence analysis completed successfully.",
        "analysis": result
    }

