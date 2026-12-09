# Load demo configuration before importing existing application modules.
import demo_app.config

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import require_roles
from app.database.connection import get_db
from app.models.user import User

from demo_app.references import get_demo_invoice_id_map
from demo_app.schemas import DemoRiskResponse
from demo_app.services.risk import analyze_demo_invoice_risk


router = APIRouter(
    prefix="/api/v1/demo",
    tags=["Public Demo - Risk Analysis"],
)


@router.get(
    "/invoices/{reference}/risk",
    response_model=DemoRiskResponse,
)
def get_demo_invoice_risk(
    reference: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("viewer")),
):
    """
    Return sanitized risk analysis for a synthetic demo invoice.

    Access is restricted to authenticated viewer accounts.
    """

    # Resolve the public reference using the server-side mapping.
    invoice_id_map = get_demo_invoice_id_map(db)
    invoice_id = invoice_id_map.get(reference)

    if invoice_id is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Demo invoice not found.",
        )

    # Run the existing risk algorithms and build a sanitized response.
    try:
        result = analyze_demo_invoice_risk(
            db=db,
            invoice_id=invoice_id,
            public_reference=reference,
        )
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Risk analysis is unavailable for this demo invoice.",
        ) from None

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Demo invoice not found.",
        )

    return result
