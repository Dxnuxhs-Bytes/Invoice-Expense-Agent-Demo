from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class VendorResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: int
    vendor_name: str
    email: str | None = None
    phone: str | None = None
    is_approved: bool
    created_at: datetime


class VendorListResponse(BaseModel):

    total: int
    vendors: list[VendorResponse]


class VendorApprovalRequest(BaseModel):
    pass


class VendorRejectionRequest(BaseModel):
    reason: str = Field(
        min_length=1,
        max_length=1000
    )
