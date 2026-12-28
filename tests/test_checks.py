import pytest

from app.models import Invoice
from app.services.checks import decide, invoice_key, run_checks

ORDERS = {"PO-1": {"vendor": "Demo Co", "items": [{"description": "Chair", "quantity": 45, "unit_price": 100}]}}


def invoice(quantity=45, price=100, **changes):
    amount = quantity * price
    data = dict(
        vendor="Demo Co", vendor_gstin="27AAAAA0000A1Z5", invoice_number="A-1", invoice_date="2026-12-28",
        po_number="PO-1", subtotal=amount, gst_rate=18, gst_amount=amount * 0.18, total=amount * 1.18,
        items=[dict(description="Chair", quantity=quantity, unit_price=price, amount=amount)],
    )
    return Invoice(**(data | changes))


def failed(inv, seen=frozenset()):
    return [c.name for c in run_checks(inv, ORDERS, set(seen)) if not c.passed]


def test_correct_invoice_is_approved():
    assert decide(run_checks(invoice(), ORDERS, set())) == "approve"


@pytest.mark.parametrize("inv, expected", [
    (invoice(quantity=50), ["purchase_order"]),
    (invoice(price=120), ["purchase_order"]),
    (invoice(po_number="PO-9"), ["purchase_order"]),
    (invoice(vendor="Someone Else"), ["purchase_order"]),
    (invoice(total=9999), ["total"]),
    (invoice(vendor_gstin="123"), ["gstin_format"]),
    (invoice(total=None), ["readable"]),
    (invoice(items=[]), ["readable"]),
])
def test_problems_are_caught(inv, expected):
    assert failed(inv) == expected


def test_same_item_split_over_two_lines_is_caught():
    line = dict(description="Chair", quantity=30, unit_price=100, amount=3000)
    inv = invoice(items=[line, line], subtotal=6000, gst_amount=1080, total=7080)
    assert failed(inv) == ["purchase_order"]


def test_duplicate_is_caught():
    assert failed(invoice(), {invoice_key(invoice())}) == ["duplicate"]
