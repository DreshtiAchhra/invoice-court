"""Creates the made-up sample invoices as PDFs."""
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

HERE = Path(__file__).parent

INVOICES = [
    ("1_correct.pdf", "Demo Lights Supply", "DLS-2001", "PO-102", "Desk Lamp", 20, 850),
    ("2_overbilled.pdf", "Demo Furniture Traders", "DFT-1001", "PO-101", "Office Chair", 50, 1200),
]


def make(filename, vendor, number, po, item, quantity, price):
    amount = quantity * price
    gst = amount * 18 / 100
    c = canvas.Canvas(str(HERE / filename), pagesize=A4, invariant=1)
    c.setFont("Helvetica-Bold", 20)
    c.drawString(50, 780, "TAX INVOICE (SAMPLE)")
    c.setFont("Helvetica", 12)
    for i, line in enumerate([
        f"Vendor: {vendor}", "Vendor GSTIN: 27AAAAA0000A1Z5", f"Invoice No: {number}",
        "Invoice Date: 2026-12-28", f"Purchase Order: {po}",
    ]):
        c.drawString(50, 740 - i * 20, line)
    rows = [("Description", "Quantity", "Unit Price", "Amount"), (item, quantity, f"{price:.2f}", f"{amount:.2f}")]
    for r, row in enumerate(rows):
        for x, value in zip((50, 250, 340, 450), row):
            c.drawString(x, 600 - r * 25, str(value))
    c.line(50, 592, 540, 592)
    for i, (label, value) in enumerate([("Subtotal", amount), ("GST 18%", gst), ("Total (INR)", amount + gst)]):
        c.drawString(340, 520 - i * 22, label)
        c.drawString(450, 520 - i * 22, f"{value:.2f}")
    c.save()


if __name__ == "__main__":
    for invoice in INVOICES:
        make(*invoice)
