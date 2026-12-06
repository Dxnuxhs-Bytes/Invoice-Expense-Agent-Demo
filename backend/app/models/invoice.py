
from datetime import date, datetime

from sqlalchemy import (
    String,
    Integer,
    Numeric,
    Date,
    DateTime,
    ForeignKey,
    Text,
    JSON,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base


class Invoice(Base):
    __tablename__ = "invoices"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    vendor_id: Mapped[int | None] = mapped_column(
        ForeignKey("vendors.id"),
        nullable=True
    )

    invoice_number: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        index=True
    )

    invoice_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True
    )

    currency: Mapped[str] = mapped_column(
        String(3),
        default="INR",
        nullable=False
    )

    subtotal: Mapped[float | None] = mapped_column(
        Numeric(14, 2),
        nullable=True
    )

    tax_amount: Mapped[float | None] = mapped_column(
        Numeric(14, 2),
        nullable=True
    )

    total_amount: Mapped[float | None] = mapped_column(
        Numeric(14, 2),
        nullable=True
    )

    # MinIO object storage key
    storage_key: Mapped[str | None] = mapped_column(
        String(500),
        unique=True,
        index=True,
        nullable=True
    )

    original_filename: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    content_type: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    # Kept for compatibility with the original project
    file_path: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="extracted",
        nullable=False
    )

    extracted_text: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    extraction_confidence: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True
    )

    validation_results: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    vendor = relationship(
        "Vendor",
        back_populates="invoices"
    )

    line_items = relationship(
        "InvoiceLineItemRecord",
        back_populates="invoice",
        cascade="all, delete-orphan"
    )
