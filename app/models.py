from decimal import Decimal

from pydantic import BaseModel, Field


class LineItem(BaseModel):
    description: str | None = None
    quantity: Decimal | None = None
    unit_price: Decimal | None = None
    amount: Decimal | None = None


class Invoice(BaseModel):
    vendor: str | None = None
    vendor_gstin: str | None = None
    invoice_number: str | None = None
    invoice_date: str | None = None
    po_number: str | None = None
    items: list[LineItem] = Field(default_factory=list)
    subtotal: Decimal | None = None
    gst_rate: Decimal | None = None
    gst_amount: Decimal | None = None
    total: Decimal | None = None


class Check(BaseModel):
    name: str
    passed: bool
    message: str


class Review(BaseModel):
    invoice: Invoice
    decision: str = Field(description="'approve' if every check passed, otherwise 'hold'")
    checks: list[Check]
