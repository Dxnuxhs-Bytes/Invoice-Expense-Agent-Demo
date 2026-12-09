from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class DemoResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")


class DemoLineItemResponse(DemoResponse):
    description: str
    quantity: Decimal | None = None
    unit_price: Decimal | None = None
    amount: Decimal | None = None


class DemoInvoiceResponse(DemoResponse):
    reference: str
    vendor_name: str | None = None
    vendor_approved: bool | None = None
    invoice_date: date | None = None
    currency: str
    subtotal: Decimal | None = None
    tax_amount: Decimal | None = None
    total_amount: Decimal | None = None
    status: str
    line_items: list[DemoLineItemResponse] = Field(default_factory=list)


class DemoInvoiceListResponse(DemoResponse):
    total: int
    invoices: list[DemoInvoiceResponse] = Field(default_factory=list)


class DemoVendorResponse(DemoResponse):
    vendor_name: str
    is_approved: bool
    invoice_count: int
    total_invoice_value: Decimal
    currency: str
    risk_score: float
    risk_level: str


class DemoVendorListResponse(DemoResponse):
    total: int
    vendors: list[DemoVendorResponse] = Field(default_factory=list)


class DemoRiskScoreComponent(DemoResponse):
    score: float
    weight: float
    weighted_contribution: float


class DemoRiskScoringBreakdown(DemoResponse):
    vendor_risk: DemoRiskScoreComponent
    invoice_anomaly: DemoRiskScoreComponent
    formula: str


class DemoRiskResponse(DemoResponse):
    reference: str
    score: float
    vendor_risk_score: float
    invoice_anomaly_score: float
    risk_level: str
    scoring_breakdown: DemoRiskScoringBreakdown
    risk_factors: list[str] = Field(default_factory=list)
    fraud_confirmed: bool = False
    automatic_decision: bool = False
    disclaimer: str



class DemoEscalationResponse(DemoResponse):
    invoice_reference: str
    description: str
    priority: str
    status: str
    created_at: datetime
    updated_at: datetime
    resolved_at: datetime | None = None


class DemoEscalationListResponse(DemoResponse):
    total: int
    escalations: list[DemoEscalationResponse] = Field(default_factory=list)


class DemoSummaryResponse(DemoResponse):
    total_invoices: int
    total_vendors: int
    pending_invoices: int
    approved_invoices: int
    rejected_invoices: int
    total_invoice_value: Decimal
    currency: str
