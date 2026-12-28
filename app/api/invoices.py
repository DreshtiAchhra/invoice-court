import json
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, HTTPException, UploadFile

from app.models import Case, HumanDecision
from app.services import agent, reader
from app.services.checks import decide, invoice_key, run_checks

router = APIRouter(prefix="/api/invoices", tags=["Invoices"])

PURCHASE_ORDERS = json.loads(
    (Path(__file__).parents[2] / "samples" / "purchase_orders.json").read_text(encoding="utf-8")
)
MIME_TYPES = {".pdf": "application/pdf", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}
MAX_BYTES = 10 * 1024 * 1024
cases: dict[str, Case] = {}  # kept in memory, so it resets when the server restarts


def get_case(case_id: str) -> Case:
    if case_id not in cases:
        raise HTTPException(404, "Case not found. Please upload the invoice again.")
    return cases[case_id]


@router.post("/review", response_model=Case, summary="Read an invoice, let the AI decide, then check the AI")
def review_invoice(file: UploadFile) -> Case:
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in MIME_TYPES:
        raise HTTPException(415, "Please upload a PDF, PNG or JPG file.")
    content = file.file.read(MAX_BYTES + 1)
    if not content or len(content) > MAX_BYTES:
        raise HTTPException(413 if content else 400, "The file must be between 1 byte and 10 MB.")

    invoice = reader.read_invoice(f"invoice{suffix}", content, MIME_TYPES[suffix])
    approved = [c.invoice for c in cases.values() if c.human_decision == "approve"]
    order = PURCHASE_ORDERS.get((invoice.po_number or "").strip().upper())
    ai = agent.decide_invoice(invoice, order, [i.invoice_number for i in approved if i.invoice_number])
    checks = run_checks(invoice, PURCHASE_ORDERS, {invoice_key(i) for i in approved})
    correct = decide(checks)
    case = Case(id=uuid4().hex, invoice=invoice, ai=ai, checks=checks,
                correct_decision=correct, ai_was_right=ai.decision == correct)
    cases[case.id] = case
    return case


@router.post("/{case_id}/decision", response_model=Case, summary="Record the person's final decision")
def record_decision(case_id: str, body: HumanDecision) -> Case:
    case = get_case(case_id)
    case.human_decision = body.decision
    return case
