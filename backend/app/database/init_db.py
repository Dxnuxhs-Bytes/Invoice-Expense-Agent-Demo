from app.database.connection import Base, engine

# Import all models so SQLAlchemy registers their tables.
from app.models import (
    Vendor,
    Invoice,
    InvoiceLineItemRecord,
    AuditLog,
    User,
    InvoiceEscalation,
    EscalationComment,
)


def create_tables():

    Base.metadata.create_all(bind=engine)

    print("Database tables created successfully!")


if __name__ == "__main__":

    create_tables()
