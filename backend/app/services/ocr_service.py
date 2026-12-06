import io
import os
import shutil
from pathlib import Path

import pymupdf
import pytesseract

from PIL import Image, ImageOps, ImageEnhance
from pytesseract import TesseractNotFoundError

from dotenv import load_dotenv
# Load environment variables from backend/.env
ENV_FILE = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(ENV_FILE)

# Configure Tesseract on Windows.
tesseract_path = (
    os.getenv("TESSERACT_CMD")
    or shutil.which("tesseract")
)

if not tesseract_path:
    default_path = Path(
        r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    )

    if default_path.exists():
        tesseract_path = str(default_path)

if tesseract_path:
    pytesseract.pytesseract.tesseract_cmd = tesseract_path


def _run_ocr(image):
    """Extract invoice text using separate header and table OCR passes."""

    if not pytesseract.pytesseract.tesseract_cmd:
        raise RuntimeError(
            "Tesseract OCR is not installed or configured. "
            "Install Tesseract and restart the backend."
        )

    image = ImageOps.grayscale(image)
    image = ImageEnhance.Contrast(image).enhance(1.5)

    try:
        language = os.getenv("TESSERACT_LANG", "eng")

        # Pass 1: Better header and seller identification.
        header_text = pytesseract.image_to_string(
            image,
            lang=language,
            config="--psm 11"
        ).strip()

        # Pass 2: Better structured invoice table extraction.
        table_text = pytesseract.image_to_string(
            image,
            lang=language,
            config="--psm 4"
        ).strip()

        if not table_text:
            raise ValueError(
                "No readable text found in the document."
            )

        if not header_text:
            return table_text

        # Extract the PSM 11 header through the INVOICE heading.
        header_lines = header_text.splitlines()

        invoice_index = next(
            (
                index
                for index, line in enumerate(header_lines)
                if "INVOICE" in line.upper()
            ),
            None
        )

        if invoice_index is None:
            return table_text

        clean_header = "\n".join(
            header_lines[:invoice_index + 1]
        ).strip()

        # Remove the less reliable PSM 4 header.
        table_lines = table_text.splitlines()

        table_invoice_index = next(
            (
                index
                for index, line in enumerate(table_lines)
                if "INVOICE" in line.upper()
            ),
            None
        )

        if table_invoice_index is None:
            return table_text

        table_body = "\n".join(
            table_lines[table_invoice_index + 1:]
        ).strip()

        if table_body:
            return f"{clean_header}\n\n{table_body}"

        return clean_header

    except TesseractNotFoundError as exc:
        raise RuntimeError(
            "Tesseract executable was not found."
        ) from exc

    except Exception as exc:
        raise RuntimeError(
            f"OCR processing failed: {exc}"
        ) from exc

    except TesseractNotFoundError as exc:
        raise RuntimeError(
            "Tesseract executable was not found."
        ) from exc

    except Exception as exc:
        raise RuntimeError(
            f"OCR processing failed: {exc}"
        ) from exc


def _extract_pdf_text(file_bytes):
    """Extract embedded PDF text, using OCR if necessary."""

    try:
        document = pymupdf.open(
            stream=file_bytes,
            filetype="pdf"
        )

        extracted_pages = []

        for page in document:
            page_text = page.get_text("text").strip()

            if page_text:
                extracted_pages.append(page_text)

        document.close()

        native_text = "\n\n".join(extracted_pages)

        # Prefer embedded text for normal digital PDFs.
        if len(native_text.strip()) >= 30:
            return native_text

        # Scanned PDF: render each page and use OCR.
        document = pymupdf.open(
            stream=file_bytes,
            filetype="pdf"
        )

        ocr_pages = []

        try:
            for page in document:
                pixmap = page.get_pixmap(
                    matrix=pymupdf.Matrix(2, 2),
                    alpha=False
                )

                image_bytes = pixmap.tobytes("png")

                image = Image.open(
                    io.BytesIO(image_bytes)
                )

                ocr_pages.append(_run_ocr(image))

        finally:
            document.close()

        result = "\n\n".join(ocr_pages).strip()

        if not result:
            raise ValueError(
                "No readable text found in the PDF."
            )

        return result

    except (RuntimeError, ValueError):
        raise

    except Exception as exc:
        raise RuntimeError(
            f"Unable to process PDF: {exc}"
        ) from exc


def extract_text_from_document(file_bytes, content_type):
    """
    Extract text from PDF, PNG and JPEG invoice documents.
    """

    if not file_bytes:
        raise ValueError("The uploaded invoice is empty.")

    if content_type == "application/pdf":
        return _extract_pdf_text(file_bytes)

    if content_type in ("image/png", "image/jpeg"):
        try:
            image = Image.open(
                io.BytesIO(file_bytes)
            )

            image.verify()

            image = Image.open(
                io.BytesIO(file_bytes)
            ).convert("RGB")

            text = _run_ocr(image)

            if not text:
                raise ValueError(
                    "No readable text found in the image."
                )

            return text

        except (RuntimeError, ValueError):
            raise

        except Exception as exc:
            raise RuntimeError(
                f"Unable to process invoice image: {exc}"
            ) from exc

    raise ValueError(
        f"Unsupported document type: {content_type}"
    )
