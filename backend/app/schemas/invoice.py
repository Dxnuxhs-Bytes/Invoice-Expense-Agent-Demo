
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class InvoiceLineItemResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: int
    description: str

    quantity: Decimal | None = None
    unit_price: Decimal | None = None
    amount: Decimal | None = None


class InvoiceResponse(BaseModel):

    id: int

    vendor_id: int | None = None
    vendor_name: str | None = None
    vendor_approved: bool | None = None

    invoice_number: str | None = None
    invoice_date: date | None = None

    currency: str

    subtotal: Decimal | None = None
    tax_amount: Decimal | None = None
    total_amount: Decimal | None = None

    original_filename: str | None = None
    storage_key: str | None = None

    status: str

    extraction_confidence: dict | None = None

    validation_results: dict | None = None

    created_at: datetime

    line_items: list[InvoiceLineItemResponse] = []


class InvoiceListResponse(BaseModel):

    total: int
    invoices: list[InvoiceResponse]

class InvoiceApprovalRequest(BaseModel):
    pass


class InvoiceRejectionRequest(BaseModel):
    reason: str
