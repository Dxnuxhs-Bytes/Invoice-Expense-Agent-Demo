
import os
from uuid import uuid4
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from botocore.exceptions import BotoCoreError, ClientError

from app.core.dependencies import require_roles
from app.models.user import User

from app.services.storage_service import upload_invoice_file


router = APIRouter(
    prefix="/api/v1/uploads",
    tags=["Invoice Upload"],
)


ALLOWED_TYPES = {
    ".pdf": "application/pdf",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
}

try:
    MAX_SIZE_MB = int(
        os.getenv("MAX_UPLOAD_SIZE_MB", "10")
    )
except ValueError as exc:
    raise RuntimeError(
        "MAX_UPLOAD_SIZE_MB must be a valid integer."
    ) from exc

if not 1 <= MAX_SIZE_MB <= 100:
    raise RuntimeError(
        "MAX_UPLOAD_SIZE_MB must be between 1 and 100."
    )

MAX_SIZE_BYTES = MAX_SIZE_MB * 1024 * 1024


def validate_file_content(file_bytes: bytes, extension: str):
    if extension == ".pdf":
        return file_bytes.startswith(b"%PDF-")

    if extension == ".png":
        return file_bytes.startswith(
            b"\x89PNG\r\n\x1a\n"
        )

    if extension in (".jpg", ".jpeg"):
        return file_bytes.startswith(b"\xff\xd8\xff")

    return False


@router.post("/")
async def upload_invoice(
    file: UploadFile = File(...),
    current_user: User = Depends(require_roles("admin", "finance_reviewer")),
):
    original_filename = Path(
        file.filename or ""
    ).name

    extension = Path(
        original_filename
    ).suffix.lower()

    if extension not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Only PDF, PNG and JPG files are allowed."
        )

    expected_content_type = ALLOWED_TYPES[extension]

    if file.content_type != expected_content_type:
        raise HTTPException(
            status_code=400,
            detail="File content type does not match its extension."
        )

    file_bytes = await file.read(MAX_SIZE_BYTES + 1)

    if not file_bytes:
        raise HTTPException(
            status_code=400,
            detail="The uploaded file is empty."
        )

    if len(file_bytes) > MAX_SIZE_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"File size must not exceed {MAX_SIZE_MB} MB."
        )

    if not validate_file_content(file_bytes, extension):
        raise HTTPException(
            status_code=400,
            detail="The file content is invalid or corrupted."
        )

    file_id = str(uuid4())

    object_key = f"invoices/{file_id}{extension}"

    await file.seek(0)

    try:
        storage_result = upload_invoice_file(
            file_object=file.file,
            object_key=object_key,
            content_type=expected_content_type,
        )

    except (BotoCoreError, ClientError, RuntimeError):
        raise HTTPException(
            status_code=503,
            detail="Unable to store the invoice. Check MinIO and try again."
        )

    finally:
        await file.close()

    return {
        "success": True,
        "message": "Invoice uploaded successfully.",
        "file_id": file_id,
        "original_filename": original_filename,
        "content_type": expected_content_type,
        "size_bytes": len(file_bytes),
        "bucket": storage_result["bucket"],
        "storage_key": storage_result["storage_key"],
    }


