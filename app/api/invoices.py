import json
from pathlib import Path

from fastapi import APIRouter, HTTPException, UploadFile
from pydantic import ValidationError
from sarvamai.core.api_error import ApiError

from app.models import Review
from app.services import reader
from app.services.checks import decide, invoice_key, run_checks

router = APIRouter(prefix="/api/invoices", tags=["Invoices"])

PURCHASE_ORDERS = json.loads(
    (Path(__file__).parents[2] / "samples" / "purchase_orders.json").read_text(encoding="utf-8")
)
MIME_TYPES = {".pdf": "application/pdf", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}
MAX_BYTES = 10 * 1024 * 1024
approved: set[tuple[str, str]] = set()  # kept in memory, so it resets when the server restarts


@router.post("/review", response_model=Review, summary="Read an invoice, check it, and approve or hold it")
def review_invoice(file: UploadFile) -> Review:
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in MIME_TYPES:
        raise HTTPException(415, "Please upload a PDF, PNG or JPG file.")
    content = file.file.read(MAX_BYTES + 1)
    if not content or len(content) > MAX_BYTES:
        raise HTTPException(413 if content else 400, "The file must be between 1 byte and 10 MB.")
    try:
        invoice = reader.read_invoice(f"invoice{suffix}", content, MIME_TYPES[suffix])
    except reader.ReaderError as error:
        raise HTTPException(502, str(error)) from error
    except ApiError as error:
        raise HTTPException(502, f"Sarvam returned an error (status {error.status_code}).") from error
    except ValidationError as error:
        raise HTTPException(502, "The invoice details came back in an unexpected format.") from error

    checks = run_checks(invoice, PURCHASE_ORDERS, approved)
    decision = decide(checks)
    if decision == "approve":
        approved.add(invoice_key(invoice))
    return Review(invoice=invoice, decision=decision, checks=checks)
