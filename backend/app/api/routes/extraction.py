import re
from typing import Literal
from decimal import Decimal

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session, selectinload
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

from app.database.connection import get_db
from app.core.dependencies import require_roles
from app.models.user import User
from app.models import Vendor, Invoice, AuditLog
from app.models.invoice_line_item import InvoiceLineItemRecord

from app.services.storage_service import download_invoice_file
from app.services.ocr_service import extract_text_from_document
from app.services.ai_extraction_service import extract_invoice_fields
from app.services.invoice_validation_service import validate_invoice_data
from app.services.arithmetic_validation_service import validate_invoice_arithmetic
from app.services.policy_validation_service import validate_invoice_policy
from app.services.rag.policy_compliance_service import (
    assess_invoice_policy_evidence,
)

router = APIRouter(
    prefix="/api/v1/extraction",
    tags=["Invoice AI Extraction"]
)


class ExtractionRequest(BaseModel):

    storage_key: str = Field(
        min_length=1,
        max_length=500
    )

    content_type: Literal[
        "application/pdf",
        "image/png",
        "image/jpeg"
    ]

    original_filename: str | None = Field(
        default=None,
        max_length=255
    )


def to_decimal(value):

    if value is None:
        return None

    return Decimal(str(value))

def validate_ocr_text(extracted_text: str) -> None:
    """
    Reject empty or poor-quality OCR output before AI extraction.
    """

    if not extracted_text or not extracted_text.strip():
        raise ValueError(
            "No readable text was found in the uploaded invoice."
        )

    text = extracted_text.strip()

    # Count letters and digits, ignoring punctuation and symbols.
    meaningful_characters = re.findall(
        r"[A-Za-z0-9]",
        text
    )

    if len(meaningful_characters) < 20:
        raise ValueError(
            "OCR could not read enough invoice information. "
            "Please upload a clearer invoice image or PDF."
        )

    # Look for common invoice-related terms.
    invoice_keywords = [
        "invoice",
        "bill",
        "vendor",
        "supplier",
        "subtotal",
        "tax",
        "gst",
        "vat",
        "total",
        "amount",
        "quantity",
        "description",
        "date",
        "payment"
    ]

    normalized_text = text.lower()

    matched_keywords = [
        keyword
        for keyword in invoice_keywords
        if re.search(
            rf"\b{re.escape(keyword)}\b",
            normalized_text
        )
    ]

    if len(matched_keywords) < 2:
        raise ValueError(
            "The uploaded document does not contain enough "
            "recognizable invoice information. "
            "Please upload a valid invoice."
        )


@router.post("/extract")
def extract_invoice(
    request: ExtractionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "finance_reviewer")),
):

    key = request.storage_key

    # Validate the MinIO object key.
    if (
        not key.startswith("invoices/")
        or ".." in key
        or "\\" in key
        or key.startswith("/")
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid invoice storage key"
        )

    # Avoid saving the same uploaded object twice.
    existing_invoice = (
        db.query(Invoice)
        .filter(Invoice.storage_key == key)
        .first()
    )

    if existing_invoice:
        raise HTTPException(
            status_code=409,
            detail=f"This invoice has already been saved. Invoice ID: {existing_invoice.id}"
        )

    try:
        # STEP 1: Download invoice from MinIO.
        raw_file = download_invoice_file(key)

        # STEP 2: Extract text using OCR.
        extracted_text = extract_text_from_document(
            raw_file,
            request.content_type
        )

        # STEP 3: Validate OCR quality before calling AI.
        validate_ocr_text(extracted_text)

        # STEP 4: Extract structured fields using AI.
        result = extract_invoice_fields(extracted_text)

        # STEP 5: Validate required invoice fields.
        validation_result = validate_invoice_data(result)

        if validation_result["validation_status"] == "failed":
            raise HTTPException(
                status_code=422,
                detail={
                    "message": "Invoice validation failed. Please review the extracted fields.",
                    "validation": validation_result
                }
            )

        # STEP 6: Validate invoice arithmetic.
        arithmetic_result = validate_invoice_arithmetic(result)

        # Arithmetic failures are retained for human review.
        # The invoice must not be discarded or approved automatically.

                # STEP 7: Validate invoice business policies.
        policy_result = validate_invoice_policy(result)

        if policy_result["policy_status"] == "failed":
            raise HTTPException(
                status_code=422,
                detail={
                    "message": (
                        "Invoice policy validation failed. "
                        "Please review the business policy violations."
                    ),
                    "policy_validation": policy_result
                }
            )

                # STEP 8: Retrieve advisory RAG policy evidence.
        try:
            rag_policy_assessment = assess_invoice_policy_evidence(
                invoice_data=result,
                top_k=4
            )

        except Exception as rag_error:
            # RAG is advisory only. Its failure must not stop
            # the existing invoice extraction workflow.
            rag_policy_assessment = {
                "assessment_type": "advisory_only",
                "status": "unavailable",
                "message": (
                    "Policy evidence retrieval is currently unavailable. "
                    "Continue with the existing validation results "
                    "and human review."
                ),
                "is_automated_decision": False,
                "sources": [],
                "evidence": [],
                "error_type": type(rag_error).__name__
            }

        # STEP 7: Check for duplicate invoices.
        normalized_vendor_name = (
            result.vendor_name.strip().lower()
            if result.vendor_name
            else None
        )
        normalized_invoice_number = (
            result.invoice_number.strip().lower()
            if result.invoice_number
            else None
        )

        existing_duplicate = None
        if normalized_vendor_name and normalized_invoice_number:
            existing_duplicate = (
                db.query(Invoice)
                .join(Vendor, Invoice.vendor_id == Vendor.id)
                .filter(
                    func.lower(func.trim(Vendor.vendor_name))
                    == normalized_vendor_name,
                    func.lower(func.trim(Invoice.invoice_number))
                    == normalized_invoice_number
                )
                .first()
            )

        if existing_duplicate:
            raise HTTPException(
                status_code=409,
                detail={
                    "message": "Duplicate invoice detected. "
                               "An invoice with this vendor and invoice number already exists.",
                    "duplicate_invoice_id": existing_duplicate.id,
                    "vendor_name": result.vendor_name,
                    "invoice_number": result.invoice_number
                }
            )

        # STEP 7: Find or create vendor.
        vendor = None

        vendor_name = (
            result.vendor_name.strip()
            if result.vendor_name
            else None
        )

        if vendor_name:

            vendor = (
                db.query(Vendor)
                .filter(
                    func.lower(Vendor.vendor_name)
                    == vendor_name.lower()
                )
                .first()
            )

            if vendor is None:

                vendor = Vendor(
                    vendor_name=vendor_name,
                    is_approved=False
                )

                db.add(vendor)
                db.flush()

                    # STEP 8: Verify vendor approval status.
        vendor_approved = (
            vendor.is_approved
            if vendor
            else False
        )

        if arithmetic_result["arithmetic_status"] == "failed":
            invoice_status = "manual_review"
        elif vendor_approved:
            invoice_status = "extracted"
        else:
            invoice_status = "pending_vendor_approval"

        # STEP 5: Create invoice record.
        invoice = Invoice(

            vendor_id=vendor.id if vendor else None,

            invoice_number=result.invoice_number,

            invoice_date=result.invoice_date,

            currency=(result.currency or "INR").upper(),

            subtotal=to_decimal(result.subtotal),

            tax_amount=to_decimal(result.tax_amount),

            total_amount=to_decimal(result.total_amount),

            storage_key=key,

            file_path=key,

            original_filename=request.original_filename,

            content_type=request.content_type,

            status=invoice_status,

                        extracted_text=extracted_text,
            extraction_confidence=None,
                        validation_results={
                "required_fields": validation_result,
                "arithmetic": arithmetic_result,
                "policy": policy_result,
                "rag_policy_assessment": rag_policy_assessment
            }
        )

        db.add(invoice)
        db.flush()

        # STEP 6: Save line items.
        for item in result.line_items:

            line_item = InvoiceLineItemRecord(

                invoice_id=invoice.id,

                description=item.description,

                quantity=to_decimal(item.quantity),

                unit_price=to_decimal(item.unit_price),

                amount=to_decimal(item.amount)
            )

            db.add(line_item)

        # STEP 7: Record audit history.
        audit = AuditLog(

            invoice_id=invoice.id,

            action="INVOICE_EXTRACTED",

            details=(
                f"Invoice extracted successfully. "
                f"Storage key: {key}"
            ),

            performed_by="system"
        )

        db.add(audit)

                # STEP 9: Record vendor verification result.
        vendor_audit = AuditLog(

            invoice_id=invoice.id,

            action=(
                "VENDOR_VERIFICATION_PASSED"
                if vendor_approved
                else "VENDOR_REVIEW_REQUIRED"
            ),

            details=(
                f"Vendor: {vendor.vendor_name if vendor else 'Unknown'}. "
                f"Vendor ID: {vendor.id if vendor else 'None'}. "
                f"Approved: {vendor_approved}. "
                f"Invoice status: {invoice_status}."
            ),

            performed_by="system"
        )

        db.add(vendor_audit)

        # STEP 10: Record invoice validation results.
        validation_audit = AuditLog(

            invoice_id=invoice.id,

            action="INVOICE_VALIDATION_COMPLETED",

            details=(
                f"Required fields: {validation_result['validation_status']}. "
                f"Arithmetic: {arithmetic_result['arithmetic_status']}. "
                f"Policy: {policy_result['policy_status']}."
            ),

            performed_by="system"
        )

        db.add(validation_audit)

        # Record an explicit audit event when arithmetic needs human review.
        if arithmetic_result["arithmetic_status"] == "failed":
            arithmetic_errors = "; ".join(
                arithmetic_result.get("errors", [])
            )

            arithmetic_audit = AuditLog(
                invoice_id=invoice.id,
                action="INVOICE_MANUAL_REVIEW_REQUIRED",
                details=(
                    "Invoice assigned to manual review because "
                    "arithmetic validation failed. "
                    f"Checks: {arithmetic_result.get('checks', {})}. "
                    f"Errors: {arithmetic_errors}"
                ),
                performed_by="system"
            )

            db.add(arithmetic_audit)

        # STEP 11: Record RAG policy assessment in audit history.
        rag_status = rag_policy_assessment.get(
            "status",
            "unknown"
        )

        rag_sources = rag_policy_assessment.get(
            "sources",
            []
        )

        rag_evidence = rag_policy_assessment.get(
            "evidence",
            []
        )

        rag_audit = AuditLog(
            invoice_id=invoice.id,

            action=(
                "RAG_POLICY_ASSESSMENT_FAILED"
                if rag_status == "unavailable"
                else "RAG_POLICY_ASSESSMENT_COMPLETED"
            ),

            details=(
                f"RAG assessment status: {rag_status}. "
                f"Assessment type: "
                f"{rag_policy_assessment.get('assessment_type', 'unknown')}. "
                f"Automated decision: "
                f"{rag_policy_assessment.get('is_automated_decision', False)}. "
                f"Evidence count: {len(rag_evidence)}. "
                f"Source count: {len(rag_sources)}. "
                f"Error type: "
                f"{rag_policy_assessment.get('error_type', 'None')}."
            ),

            performed_by="system"
        )

        db.add(rag_audit)

        # STEP 12: Commit all database changes together.
        db.commit()

        # STEP 9: Reload the saved record.
        saved_invoice = (
            db.query(Invoice)
            .options(
                selectinload(Invoice.line_items),
                selectinload(Invoice.vendor)
            )
            .filter(Invoice.id == invoice.id)
            .first()
        )

        return {
            "success": True,

            "message": "Invoice extracted and saved successfully.",

            "invoice_id": saved_invoice.id,

            "validation": validation_result,

            "arithmetic_validation": arithmetic_result,

            "policy_validation": policy_result,

            "rag_policy_assessment": rag_policy_assessment,

            "vendor_name": (
                saved_invoice.vendor.vendor_name
                if saved_invoice.vendor
                else None
            ),

            "vendor_approved": (
    saved_invoice.vendor.is_approved
    if saved_invoice.vendor
    else None
),

"invoice_status": saved_invoice.status,

            "extracted_text": extracted_text,

            "extracted_data": result.model_dump(
                mode="json"
            ),

            "database_status": "saved"
        }

    except HTTPException:
        db.rollback()
        raise

    except ValueError as exc:

        db.rollback()

        raise HTTPException(
            status_code=422,
            detail=str(exc)
        ) from exc

    except RuntimeError as exc:

        db.rollback()

        detail = str(exc)

        status_code = (
            503
            if "OPENAI_API_KEY" in detail
            or "service" in detail.lower()
            else 502
        )

        raise HTTPException(
            status_code=status_code,
            detail=detail
        ) from exc

    except IntegrityError as exc:

        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="This invoice could not be saved because of a database constraint. Check for duplicate records."
        ) from exc

    except Exception as exc:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Invoice processing failed while saving the database record."
        ) from exc

    finally:
        db.close()

