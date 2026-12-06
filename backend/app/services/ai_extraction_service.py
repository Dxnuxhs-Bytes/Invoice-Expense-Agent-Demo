import os
import re
import json
from decimal import Decimal
from datetime import date
from pathlib import Path
from typing import Optional

import requests
from dotenv import load_dotenv
from pydantic import BaseModel, Field, ConfigDict


# Load environment variables from backend/.env
ENV_FILE = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(ENV_FILE)

OLLAMA_URL = os.getenv(
    "OLLAMA_URL",
    "http://localhost:11434/api/chat"
)

OLLAMA_MODEL = os.getenv(
    "OLLAMA_MODEL",
    "qwen2.5:1.5b"
)


class ExtractionConfidence(BaseModel):
    model_config = ConfigDict(extra="ignore")

    vendor_name: Optional[float] = None
    invoice_number: Optional[float] = None
    invoice_date: Optional[float] = None
    subtotal: Optional[float] = None
    tax_amount: Optional[float] = None
    total_amount: Optional[float] = None


class ExtractedLineItem(BaseModel):
    model_config = ConfigDict(extra="ignore")

    description: str = "Unknown item"
    quantity: Optional[Decimal] = None
    unit_price: Optional[Decimal] = None
    amount: Optional[Decimal] = None


class InvoiceExtractionResult(BaseModel):
    model_config = ConfigDict(extra="ignore")

    vendor_name: Optional[str] = None
    invoice_number: Optional[str] = None
    invoice_date: Optional[date] = None
    currency: str = "INR"
    subtotal: Optional[Decimal] = None
    tax_amount: Optional[Decimal] = None
    total_amount: Optional[Decimal] = None

    line_items: list[ExtractedLineItem] = Field(
        default_factory=list
    )

    confidence: ExtractionConfidence = Field(
        default_factory=ExtractionConfidence
    )


def _extract_labelled_amount(
    text: str,
    labels: list[str]
) -> Optional[Decimal]:
    """
    Extract an amount only when it appears on a clearly
    labelled invoice line. Does not calculate missing values.
    """

    label_pattern = "|".join(
        re.escape(label) for label in labels
    )

    pattern = re.compile(
        rf"^\s*(?:{label_pattern})\s*[:\-]\s*"
        r"(?:INR\s*)?[₹]?\s*"
        r"([0-9][0-9,]*(?:\.[0-9]{1,2})?)\s*$",
        re.IGNORECASE
    )

    for line in text.splitlines():
        match = pattern.match(line)

        if match:
            amount_text = match.group(1).replace(",", "")
            return Decimal(amount_text)

    return None

def _extract_vendor_from_header(
    extracted_text: str
) -> Optional[str]:
    """
    Identify the seller from the invoice header immediately
    preceding the INVOICE heading.

    Returns None when the header cannot be identified safely.
    """

    lines = extracted_text.splitlines()

    # Prefer an explicitly labelled seller over generic invoice headings.
    labelled_vendor_pattern = re.compile(
        r"^\s*(?:vendor|supplier|seller)(?:\s+name)?\s*[:\-]\s*(.*?)\s*$",
        re.IGNORECASE
    )

    for line in lines:
        labelled_match = labelled_vendor_pattern.match(line)

        if labelled_match:
            candidate = labelled_match.group(1).strip()
            candidate = re.sub(
                r"^[^A-Za-z0-9]+|[^A-Za-z0-9&.,'()\- ]+$",
                "",
                candidate
            ).strip()

            if candidate and len(candidate) >= 3:
                return candidate

    ignored_lines = {
        "invoice",
        "tax",
        "tax invoice",
        "commercial",
        "commercial invoice",
        "pro forma",
        "pro forma invoice",
        "bill to",
        "billed to",
        "customer",
        "ship to",
    }

    for index, line in enumerate(lines):
        match = re.search(r"\bINVOICE\b", line, re.IGNORECASE)

        if not match:
            continue

        # Handle a seller name and INVOICE on the same line.
        header_text = line[:match.start()].strip()

        if header_text:
            candidate = header_text
        else:
            # Otherwise, use the previous meaningful line.
            candidate = ""

            for previous_line in reversed(lines[:index]):
                previous_line = previous_line.strip()

                if not previous_line:
                    continue

                cleaned = re.sub(
                    r"^[^A-Za-z0-9]+|[^A-Za-z0-9&.,'()\- ]+$",
                    "",
                    previous_line
                ).strip()

                if len(cleaned) >= 3:
                    candidate = cleaned
                    break

        candidate = re.sub(
            r"^[^A-Za-z0-9]+|[^A-Za-z0-9&.,'()\- ]+$",
            "",
            candidate
        ).strip()

        if (
            candidate
            and candidate.lower() not in ignored_lines
            and len(candidate) >= 3
        ):
            return candidate

        return None

    return None

def _apply_labelled_amount_fallback(
    result: InvoiceExtractionResult,
    extracted_text: str
) -> InvoiceExtractionResult:
    """
    Prefer explicitly labelled OCR amounts over values
    that the AI may have missed or misclassified.
    """

    subtotal = _extract_labelled_amount(
        extracted_text,
        ["subtotal", "sub total", "sub-total"]
    )

    tax_amount = _extract_labelled_amount(
        extracted_text,
        ["tax", "tax amount", "gst", "vat", "sales tax"]
    )

    total_amount = _extract_labelled_amount(
        extracted_text,
        ["grand total", "invoice total", "total amount", "total"]
    )

    if subtotal is not None:
        result.subtotal = subtotal

    if tax_amount is not None:
        result.tax_amount = tax_amount

    if total_amount is not None:
        result.total_amount = total_amount

    return result
def _extract_table_line_items(
    extracted_text: str
) -> list[ExtractedLineItem]:
    """
    Extract line items from OCR table rows containing:
    item number, description, quantity, unit price, amount.
    """

    items = []

    number_pattern = (
        r"(?:INR\s*)?[₹]?\s*"
        r"([0-9][0-9,]*(?:\.[0-9]{1,2})?)"
    )

    row_pattern = re.compile(
        rf"^\s*(?:\d{{1,3}})\s*[|.)]?\s*"
        rf"(.+?)\s+"
        rf"(\d+(?:\.\d+)?)\s+"
        rf"{number_pattern}\s+"
        rf"{number_pattern}\s*$"
    )

    for line in extracted_text.splitlines():
        match = row_pattern.match(line)

        if not match:
            continue

        description = match.group(1).strip()

        quantity = Decimal(match.group(2))
        unit_price = Decimal(match.group(3).replace(",", ""))
        amount = Decimal(match.group(4).replace(",", ""))

        if not description:
            continue

        items.append(
            ExtractedLineItem(
                description=description,
                quantity=quantity,
                unit_price=unit_price,
                amount=amount,
            )
        )

    return items

def _extract_labelled_line_items(
    extracted_text: str
) -> list[ExtractedLineItem]:
    """
    Recover line items from explicitly labelled OCR fields.
    Does not calculate or invent missing values.
    """

    lines = extracted_text.splitlines()
    items = []

    def extract_number(line: str, label: str):
        pattern = re.compile(
            rf"^\s*{re.escape(label)}\s*[:\-]\s*"
            r"(?:INR\s*)?[₹]?\s*"
            r"([0-9][0-9,]*(?:\.[0-9]+)?)\s*$",
            re.IGNORECASE
        )

        match = pattern.match(line)

        if not match:
            return None

        return Decimal(match.group(1).replace(",", ""))

    for index, line in enumerate(lines):

        description_match = re.match(
            r"^\s*Description\s*[:\-]\s*(.+?)\s*$",
            line,
            re.IGNORECASE
        )

        if not description_match:
            continue

        description = description_match.group(1).strip()

        if not description:
            continue

        quantity = None
        unit_price = None
        amount = None

        for next_line in lines[index + 1:]:

            if re.match(
                r"^\s*Description\s*[:\-]",
                next_line,
                re.IGNORECASE
            ):
                break

            if re.match(
                r"^\s*(subtotal|sub total|tax|gst|vat|grand total|invoice total|total)\s*[:\-]",
                next_line,
                re.IGNORECASE
            ):
                break

            if quantity is None:
                quantity = extract_number(
                    next_line, "Quantity"
                )

            if unit_price is None:
                unit_price = extract_number(
                    next_line, "Unit Price"
                )

            if amount is None:
                amount = extract_number(
                    next_line, "Amount"
                )

        if any(
            value is not None
            for value in (quantity, unit_price, amount)
        ):
            items.append(
                ExtractedLineItem(
                    description=description,
                    quantity=quantity,
                    unit_price=unit_price,
                    amount=amount
                )
            )

    return items


def _normalize_invoice_numbers(data: dict) -> dict:
    """
    Normalize comma-separated numeric strings before
    Pydantic Decimal validation.
    """

    decimal_fields = {
        "subtotal",
        "tax_amount",
        "total_amount",
        "quantity",
        "unit_price",
        "amount",
    }

    def normalize(value):
        if isinstance(value, dict):
            return {
                key: normalize(item)
                for key, item in value.items()
            }

        if isinstance(value, list):
            return [normalize(item) for item in value]

        if isinstance(value, str):
            cleaned = value.strip()

            if re.fullmatch(
                r"[+-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?",
                cleaned
            ):
                return cleaned.replace(",", "")

        return value

    for field in decimal_fields:
        if field in data:
            data[field] = normalize(data[field])

    if isinstance(data.get("line_items"), list):
        data["line_items"] = [
            {
                key: normalize(value)
                if key in decimal_fields else value
                for key, value in item.items()
            }
            for item in data["line_items"]
        ]

    return data

def extract_invoice_fields(extracted_text: str):
    """
    Use local Ollama AI to convert OCR text into
    structured invoice information.
    """

    if not extracted_text or not extracted_text.strip():
        raise ValueError(
            "Invoice text is empty. OCR extraction failed."
        )

    prompt = f"""
You are an accurate invoice data extraction system.

Extract invoice information ONLY from the source text below.

IMPORTANT FIELD INSTRUCTIONS:

1. vendor_name:
   Extract the SELLER or SUPPLIER who ISSUED the invoice.

   IMPORTANT:
   - The company name in the invoice header or issuer branding
     is normally the vendor.
   - The company shown under "Bill To", "Billed To",
     "Customer", or "Ship To" is the BUYER, not the vendor.
   - Never use the buyer's name as vendor_name.
   - If the seller cannot be identified confidently,
     return null.

2. invoice_number:
   Extract the actual invoice number. Do not invent one.

3. invoice_date:
   Extract the invoice date in YYYY-MM-DD format.

4. currency:
   Extract the currency as a three-letter ISO code.
   Use INR only if the invoice indicates Indian Rupees.

5. subtotal:
   Extract the amount explicitly labelled Subtotal,
   Sub Total, or Sub-total.
   Do not use a line-item amount or grand total.

6. tax_amount:
   Extract the amount explicitly labelled Tax, Tax Amount,
   GST, VAT, or Sales Tax.
   Do not confuse tax with subtotal or total.

7. total_amount:
   Extract the final invoice amount labelled Total,
   Total Amount, Invoice Total, or Grand Total.
   Prefer Grand Total when both are present.

8. line_items:
   Extract each identifiable item with its description,
   quantity, unit price, and amount.

STRICT RULES:

- Never invent missing invoice information.
- Return null for unavailable fields.
- Do not calculate subtotal, tax, or total.
- Monetary fields must contain numbers only.
- Quantity and unit price must be numbers or null.
- Do not generate confidence scores. Return null for every confidence field.
- Return valid JSON matching the supplied schema.
- Do not include Markdown or explanations.

SOURCE INVOICE TEXT:

{extracted_text}
"""

    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": OLLAMA_MODEL,
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "Extract invoice fields accurately. "
                            "Use only the supplied source text. "
                            "Never invent values."
                        )
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                "format": InvoiceExtractionResult.model_json_schema(),
                "stream": False,
                "options": {
                    "temperature": 0
                }
            },
            timeout=180
        )

        response.raise_for_status()

        response_data = response.json()

        content = (
            response_data.get("message", {})
            .get("content", "")
        )

        if not content:
            raise ValueError(
                "Ollama returned an empty response."
            )

        # Parse the AI response before Pydantic validation.
        ai_data = json.loads(content)

        if not isinstance(ai_data, dict):
            raise ValueError(
                "Ollama returned an invalid invoice JSON object."
            )

        # Normalize formatted monetary and quantity values.
        ai_data = _normalize_invoice_numbers(ai_data)

        # Validate the normalized extraction data.
        result = InvoiceExtractionResult.model_validate(ai_data)

        # Prefer the seller identified from the invoice header.
        header_vendor = _extract_vendor_from_header(extracted_text)

        if header_vendor:
            result.vendor_name = header_vendor

        # Recover explicitly labelled amounts if AI misses them.
        result = _apply_labelled_amount_fallback(
            result,
            extracted_text
        )

        # Prefer structured OCR table rows over AI-generated line items.
        table_items = _extract_table_line_items(extracted_text)

        if table_items:
            result.line_items = table_items
        elif not result.line_items:
            result.line_items = _extract_labelled_line_items(
                extracted_text
            )

        return result

    except requests.exceptions.ConnectionError as exc:
        raise RuntimeError(
            "Unable to connect to Ollama. "
            "Make sure Ollama is running."
        ) from exc

    except requests.exceptions.Timeout as exc:
        raise RuntimeError(
            "Ollama extraction timed out."
        ) from exc

    except requests.exceptions.RequestException as exc:
        raise RuntimeError(
            f"Ollama API request failed: {exc}"
        ) from exc

    except ValueError as exc:
        raise ValueError(
            f"Invoice AI extraction returned invalid data: {exc}"
        ) from exc

    except Exception as exc:
        raise RuntimeError(
            f"Invoice AI extraction failed: {exc}"
        ) from exc
