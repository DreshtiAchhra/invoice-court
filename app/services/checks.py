"""Plain-code checks. The AI never decides whether the numbers are right."""
import re
from decimal import Decimal

from app.models import Check, Decision, Invoice

GSTIN = re.compile(r"\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]")
TOLERANCE = Decimal("1")  # invoices are often rounded to the nearest rupee


def _key(text: str | None) -> str:
    return " ".join((text or "").lower().split())


def _close(a: Decimal, b: Decimal) -> bool:
    return abs(a - b) <= TOLERANCE


def _missing(inv: Invoice) -> list[str]:
    missing = [name for name, value in inv if value is None or value == "" or value == []]
    for n, item in enumerate(inv.items, 1):
        missing += [f"line {n} {name}" for name, value in item if value is None or value == ""]
    return missing


def run_checks(inv: Invoice, purchase_orders: dict, seen: set[tuple[str, str]]) -> list[Check]:
    missing = _missing(inv)
    if missing:
        # Without every value we can't check the sums, so a person has to look.
        return [Check(name="readable", passed=False, message="Could not read: " + ", ".join(missing))]

    checks = [Check(name="readable", passed=True, message="All details were read")]

    def add(name: str, problems: list[str], ok: str) -> None:
        checks.append(Check(name=name, passed=not problems, message="; ".join(problems) or ok))

    add("line_amounts", [
        f"{i.description}: {i.quantity} x {i.unit_price} is {i.quantity * i.unit_price}, but the invoice says {i.amount}"
        for i in inv.items if not _close(i.quantity * i.unit_price, i.amount)
    ], "Every line adds up")

    line_sum = sum(i.amount for i in inv.items)
    add("subtotal", [] if _close(line_sum, inv.subtotal) else
        [f"Lines add up to {line_sum}, but the subtotal says {inv.subtotal}"], "Subtotal is correct")

    gst = inv.subtotal * inv.gst_rate / 100
    add("gst", [] if _close(gst, inv.gst_amount) else
        [f"GST at {inv.gst_rate}% should be {gst}, but the invoice says {inv.gst_amount}"], "GST is correct")

    total = inv.subtotal + inv.gst_amount
    add("total", [] if _close(total, inv.total) else
        [f"Total should be {total}, but the invoice says {inv.total}"], "Total is correct")

    add("gstin_format", [] if GSTIN.fullmatch(inv.vendor_gstin.strip().upper()) else
        [f"{inv.vendor_gstin} is not a valid GSTIN format"], "GSTIN format looks right")

    add("purchase_order", _po_problems(inv, purchase_orders), "Matches the purchase order")

    add("duplicate", [f"Invoice {inv.invoice_number} was already approved"] if invoice_key(inv) in seen else [],
        "Not seen before")
    return checks


def _po_problems(inv: Invoice, purchase_orders: dict) -> list[str]:
    po = purchase_orders.get(inv.po_number.strip().upper())
    if po is None:
        return [f"Purchase order {inv.po_number} was not found"]
    problems = []
    if _key(po["vendor"]) != _key(inv.vendor):
        problems.append(f"The order was placed with {po['vendor']}, not {inv.vendor}")
    ordered = {_key(i["description"]): i for i in po["items"]}
    billed: dict[str, Decimal] = {}
    for item in inv.items:
        key = _key(item.description)
        if key not in ordered:
            problems.append(f"{item.description} was never ordered")
            continue
        billed[key] = billed.get(key, Decimal(0)) + item.quantity
        price = Decimal(str(ordered[key]["unit_price"]))
        if item.unit_price > price:
            problems.append(f"{item.description}: billed at {item.unit_price}, but the agreed price is {price}")
    for key, quantity in billed.items():
        if quantity > ordered[key]["quantity"]:
            extra = quantity - ordered[key]["quantity"]
            cost = extra * Decimal(str(ordered[key]["unit_price"]))
            problems.append(
                f"{ordered[key]['description']}: billed for {quantity}, but only {ordered[key]['quantity']} were ordered "
                f"({extra} extra, worth Rs {cost} before GST)"
            )
    return problems


def invoice_key(inv: Invoice) -> tuple[str, str]:
    return _key(inv.vendor_gstin), _key(inv.invoice_number)


def decide(checks: list[Check]) -> Decision:
    return "approve" if all(c.passed for c in checks) else "hold"
