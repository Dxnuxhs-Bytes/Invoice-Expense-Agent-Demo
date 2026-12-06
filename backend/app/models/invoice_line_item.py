
from sqlalchemy import (
    Integer,
    String,
    Numeric,
    ForeignKey
)

from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base


class InvoiceLineItemRecord(Base):

    __tablename__ = "invoice_line_items"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    invoice_id: Mapped[int] = mapped_column(
        ForeignKey("invoices.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    description: Mapped[str] = mapped_column(
        String(500),
        nullable=False
    )

    quantity: Mapped[float | None] = mapped_column(
        Numeric(14, 3),
        nullable=True
    )

    unit_price: Mapped[float | None] = mapped_column(
        Numeric(14, 2),
        nullable=True
    )

    amount: Mapped[float | None] = mapped_column(
        Numeric(14, 2),
        nullable=True
    )

    invoice = relationship(
        "Invoice",
        back_populates="line_items"
    )
