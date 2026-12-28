from decimal import Decimal
from typing import Literal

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


Decision = Literal["approve", "hold"]


class AiDecision(BaseModel):
    decision: Decision
    reason: str


class Case(BaseModel):
    id: str
    invoice: Invoice
    ai: AiDecision
    checks: list[Check]
    correct_decision: Decision = Field(description="What the checks say should happen")
    ai_was_right: bool
    human_decision: Decision | None = Field(default=None, description="The final say belongs to a person")


class HumanDecision(BaseModel):
    decision: Decision


class Line(BaseModel):
    speaker: Literal["finance", "manager", "judge"]
    text: str


class Trial(BaseModel):
    case_id: str
    ai_was_right: bool
    correct_decision: Decision
    lines: list[Line]
    backup_used: bool = Field(description="True if the ready-made script was used instead of Sarvam 105B")
