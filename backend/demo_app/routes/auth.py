from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from demo_app.config import DEMO_USER_EMAIL
from demo_app.rate_limit import (
    check_demo_rate_limit,
    record_demo_request,
)

from app.core.security import create_access_token
from app.database.connection import get_db
from app.models.user import User
from app.schemas.auth import TokenResponse


router = APIRouter(
    prefix="/api/v1/auth",
    tags=["Demo Authentication"],
)


@router.post("/demo-session", response_model=TokenResponse)
def create_demo_session(
    request: Request,
    db: Session = Depends(get_db),
):
    client_ip = request.client.host if request.client else "unknown"

    retry_after = check_demo_rate_limit(client_ip)

    if retry_after is not None:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many demo session requests. Try again later.",
            headers={"Retry-After": str(retry_after)},
        )

    record_demo_request(client_ip)

    demo_user = db.query(User).filter(
        User.email == DEMO_USER_EMAIL
    ).first()

    if (
        demo_user is None
        or not demo_user.is_active
        or demo_user.role != "viewer"
    ):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The public demo is temporarily unavailable.",
        )

    access_token, expires_in = create_access_token(
        user_id=demo_user.id,
        role="viewer",
        token_version=demo_user.token_version,
    )

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=expires_in,
    )
