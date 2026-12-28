"""Reads an invoice with Sarvam Document AI."""
import json
import os
import time

from sarvamai import SarvamAI

from app.models import Invoice

FINISHED = {"completed", "partially_completed", "failed", "rejected"}


def _field(kind: str, description: str) -> dict:
    return {"type": kind, "description": description}


SCHEMA = {
    "type": "object",
    "properties": {
        "vendor": _field("string", "Name of the company that issued the invoice"),
        "vendor_gstin": _field("string", "15-character GSTIN of the vendor"),
        "invoice_number": _field("string", "Invoice number"),
        "invoice_date": _field("string", "Invoice date"),
        "po_number": _field("string", "Purchase order number, for example PO-101"),
        "items": {
            "type": "array",
            "description": "Every billed line",
            "items": {
                "type": "object",
                "properties": {
                    "description": _field("string", "Item name"),
                    "quantity": _field("number", "Quantity billed"),
                    "unit_price": _field("number", "Price for one unit"),
                    "amount": _field("number", "Line amount as printed, before GST"),
                },
            },
        },
        "subtotal": _field("number", "Amount before GST, as printed"),
        "gst_rate": _field("number", "Total GST percentage, for example 18"),
        "gst_amount": _field("number", "Total GST amount, as printed"),
        "total": _field("number", "Final total, as printed"),
    },
}


class ReaderError(Exception):
    pass


def read_invoice(filename: str, content: bytes, mime: str, timeout: float = 90) -> Invoice:
    key = os.getenv("SARVAM_API_KEY")
    if not key:
        raise ReaderError("SARVAM_API_KEY is missing. Add it to the .env file.")
    client = SarvamAI(api_subscription_key=key)
    job = client.doc_ai.extract(
        file=[(filename, content, mime)], schema=json.dumps(SCHEMA), language="en-IN", output_format="json",
    )
    deadline = time.monotonic() + timeout
    while (status := client.doc_ai.get_status(job_id=job.job_id).status) not in FINISHED:
        if time.monotonic() > deadline:
            raise ReaderError("Reading the invoice took too long. Please try again.")
        time.sleep(2)
    if status in {"failed", "rejected"}:
        raise ReaderError(f"Document AI could not read this file ({status}).")
    return Invoice.model_validate(client.doc_ai.get_results(job_id=job.job_id).result)
