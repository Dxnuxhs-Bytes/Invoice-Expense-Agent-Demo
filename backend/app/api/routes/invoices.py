from sqlalchemy import func
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from pathlib import Path
from mimetypes import guess_type
from sqlalchemy.orm import Session, selectinload

from app.database.connection import get_db
from app.core.dependencies import require_roles
from app.models.user import User
from app.models import Invoice, AuditLog
from app.schemas.invoice import (
    InvoiceResponse,
    InvoiceListResponse,
    InvoiceApprovalRequest,
    InvoiceRejectionRequest,
)
from app.services.workflow_service import evaluate_invoice_workflow
from app.services.storage_service import download_invoice_file


router = APIRouter(
    prefix="/api/v1/invoices",
    tags=["Invoices"]
)


@router.get("/", response_model=InvoiceListResponse)
def get_invoices(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(require_roles("admin", "finance_reviewer", "viewer")),
    db: Session = Depends(get_db)
):

    query = db.query(Invoice)

    total = query.count()

    invoices = (
        query
        .options(
            selectinload(Invoice.vendor),
            selectinload(Invoice.line_items)
        )
        .order_by(Invoice.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    results = []

    for invoice in invoices:

        results.append(

            InvoiceResponse(

                id=invoice.id,

                vendor_id=invoice.vendor_id,

                vendor_name=(
                    invoice.vendor.vendor_name
                    if invoice.vendor
                    else None
                ),

                vendor_approved=(
                    invoice.vendor.is_approved
                    if invoice.vendor
                    else None
                ),

                invoice_number=invoice.invoice_number,

                invoice_date=invoice.invoice_date,

                currency=invoice.currency,

                subtotal=invoice.subtotal,

                tax_amount=invoice.tax_amount,

                total_amount=invoice.total_amount,

                original_filename=invoice.original_filename,

                storage_key=invoice.storage_key,

                status=invoice.status,

                extraction_confidence=invoice.extraction_confidence,

                validation_results=invoice.validation_results,
                created_at=invoice.created_at,

                line_items=invoice.line_items
            )
        )

    return InvoiceListResponse(
        total=total,
        invoices=results
    )


@router.get("/{invoice_id}/audit-history")
def get_invoice_audit_history(
    invoice_id: int,
    current_user: User = Depends(require_roles("admin", "finance_reviewer", "viewer")),
    db: Session = Depends(get_db)
):
    invoice = (
        db.query(Invoice)
        .filter(Invoice.id == invoice_id)
        .first()
    )

    if invoice is None:
        raise HTTPException(
            status_code=404,
            detail="Invoice not found"
        )

    # Retrieve audit events in chronological order
    audit_logs = (
        db.query(AuditLog)
        .filter(AuditLog.invoice_id == invoice_id)
        .order_by(
            AuditLog.created_at.asc(),
            AuditLog.id.asc()
        )
        .all()
    )

    return {
        "invoice_id": invoice_id,
        "total": len(audit_logs),
        "audit_history": [
            {
                "id": log.id,
                "action": log.action,
                "details": log.details,
                "performed_by": log.performed_by,
                "created_at": log.created_at
            }
            for log in audit_logs
        ]
    }


@router.get("/{invoice_id}", response_model=InvoiceResponse)
def get_invoice(
    invoice_id: int,
    current_user: User = Depends(require_roles("admin", "finance_reviewer", "viewer")),
    db: Session = Depends(get_db)
):
    invoice = (
        db.query(Invoice)
        .options(
            selectinload(Invoice.vendor),
            selectinload(Invoice.line_items)
        )
        .filter(Invoice.id == invoice_id)
        .first()
    )

    if invoice is None:

        raise HTTPException(
            status_code=404,
            detail="Invoice not found"
        )

    return InvoiceResponse(
        id=invoice.id,
        vendor_id=invoice.vendor_id,
        vendor_name=(
            invoice.vendor.vendor_name
            if invoice.vendor
            else None
        ),
        vendor_approved=(
            invoice.vendor.is_approved
            if invoice.vendor
            else None
        ),
        invoice_number=invoice.invoice_number,
        invoice_date=invoice.invoice_date,
        currency=invoice.currency,
        subtotal=invoice.subtotal,
        tax_amount=invoice.tax_amount,
        total_amount=invoice.total_amount,
        original_filename=invoice.original_filename,
        storage_key=invoice.storage_key,
        status=invoice.status,
        extraction_confidence=invoice.extraction_confidence,
        validation_results=invoice.validation_results,
        created_at=invoice.created_at,
        line_items=invoice.line_items
    )


@router.get("/{invoice_id}/document")
def get_invoice_document(
    invoice_id: int,
    download: bool = Query(default=False),
    current_user: User = Depends(require_roles("admin", "finance_reviewer")),
    db: Session = Depends(get_db)
):
    invoice = db.query(Invoice).filter(
        Invoice.id == invoice_id
    ).first()

    if invoice is None:
        raise HTTPException(
            status_code=404,
            detail="Invoice not found"
        )

    if not invoice.storage_key:
        raise HTTPException(
            status_code=404,
            detail="Original invoice document is unavailable"
        )

    try:
        file_contents = download_invoice_file(invoice.storage_key)
    except RuntimeError as exc:
        raise HTTPException(
            status_code=502,
            detail="Unable to retrieve the original invoice document"
        ) from exc

    allowed_types = {
        "application/pdf",
        "image/png",
        "image/jpeg"
    }

    filename = Path(
        invoice.original_filename or "invoice"
    ).name

    filename = filename.replace('"', "").replace("\r", "").replace("\n", "")

    content_type = invoice.content_type

    if content_type not in allowed_types:
        content_type, _ = guess_type(filename)

    if content_type not in allowed_types:
        raise HTTPException(
            status_code=415,
            detail="Unsupported invoice document format"
        )

    disposition = "attachment" if download else "inline"

    return Response(
        content=file_contents,
        media_type=content_type,
        headers={
            "Content-Disposition": f'{disposition}; filename="{filename}"',
            "X-Content-Type-Options": "nosniff"
        }
    )


# --------------------------------------------------
# INVOICE APPROVAL
# --------------------------------------------------

@router.post("/{invoice_id}/approve")
def approve_invoice(
    invoice_id: int,
    request: InvoiceApprovalRequest,
    current_user: User = Depends(require_roles("admin", "finance_reviewer")),
    db: Session = Depends(get_db)
):

    # STEP 1: Retrieve invoice.
    invoice = (
        db.query(Invoice)
        .filter(Invoice.id == invoice_id)
        .first()
    )

    if invoice is None:
        raise HTTPException(
            status_code=404,
            detail="Invoice not found"
        )

    # STEP 2: Prevent repeated decisions.
    if invoice.status in ["approved", "rejected"]:
        raise HTTPException(
            status_code=400,
            detail=f"Invoice is already {invoice.status}."
        )

    # STEP 3: Check vendor approval.
    vendor_approved = (
        invoice.vendor.is_approved
        if invoice.vendor
        else False
    )

        # STEP 4: Check for duplicate invoices.
    is_duplicate = False

    if invoice.vendor_id and invoice.invoice_number:

        normalized_invoice_number = (
            invoice.invoice_number.strip().lower()
        )

        duplicate = (
            db.query(Invoice.id)
            .filter(
                Invoice.vendor_id == invoice.vendor_id,
                func.lower(func.trim(Invoice.invoice_number))
                == normalized_invoice_number,
                Invoice.id != invoice.id
            )
            .first()
        )

        is_duplicate = duplicate is not None

    # STEP 5: Evaluate workflow eligibility.
    workflow_result = evaluate_invoice_workflow(
        validation_results=invoice.validation_results,
        vendor_approved=vendor_approved,
        is_duplicate=is_duplicate
    )

    if workflow_result["workflow_status"] != "ready_for_approval":
        raise HTTPException(
            status_code=400,
            detail={
                "message": "Invoice is not eligible for approval.",
                "workflow_result": workflow_result
            }
        )

    # STEP 5: Update invoice status.
    invoice.status = "approved"

    # STEP 6: Record approval in audit history.
    audit_log = AuditLog(
        invoice_id=invoice.id,
        action="INVOICE_APPROVED",
        details="Invoice approved after all workflow checks passed.",
        performed_by=current_user.email
    )

    db.add(audit_log)

    # STEP 7: Save changes.
    try:
        db.commit()
        db.refresh(invoice)

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to approve invoice."
        )

    return {
        "message": "Invoice approved successfully.",
        "invoice_id": invoice.id,
        "status": invoice.status,
        "reviewed_by": current_user.email
    }

# --------------------------------------------------
# INVOICE REJECTION
# --------------------------------------------------

@router.post("/{invoice_id}/reject")
def reject_invoice(
    invoice_id: int,
    request: InvoiceRejectionRequest,
    current_user: User = Depends(require_roles("admin", "finance_reviewer")),
    db: Session = Depends(get_db)
):

    # STEP 1: Validate rejection reason.
    reason = request.reason.strip()

    if not reason:
        raise HTTPException(
            status_code=422,
            detail="Rejection reason cannot be empty."
        )

    # STEP 2: Retrieve invoice.
    invoice = (
        db.query(Invoice)
        .filter(Invoice.id == invoice_id)
        .first()
    )

    if invoice is None:
        raise HTTPException(
            status_code=404,
            detail="Invoice not found"
        )

    # STEP 3: Prevent repeated decisions.
    if invoice.status in ["approved", "rejected"]:
        raise HTTPException(
            status_code=400,
            detail=f"Invoice is already {invoice.status}."
        )

    # STEP 4: Update invoice status.
    invoice.status = "rejected"

    # STEP 5: Record rejection in audit history.
    audit_log = AuditLog(
        invoice_id=invoice.id,
        action="INVOICE_REJECTED",
        details=f"Rejection reason: {reason}",
        performed_by=current_user.email
    )

    db.add(audit_log)

    # STEP 6: Save changes.
    try:
        db.commit()
        db.refresh(invoice)

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to reject invoice."
        )

    return {
        "message": "Invoice rejected successfully.",
        "invoice_id": invoice.id,
        "status": invoice.status,
        "reviewed_by": current_user.email,
        "reason": reason
    }
