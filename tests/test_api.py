import pytest
from fastapi.testclient import TestClient

from app.api import invoices
from app.main import app
from app.models import AiDecision, Invoice

client = TestClient(app)


@pytest.fixture(autouse=True)
def fake_sarvam(monkeypatch):
    invoices.cases.clear()
    lamp = Invoice(
        vendor="Demo Lights Supply", vendor_gstin="27AAAAA0000A1Z5", invoice_number="DLS-2001",
        invoice_date="2026-12-28", po_number="PO-102", subtotal=17000, gst_rate=18, gst_amount=3060, total=20060,
        items=[dict(description="Desk Lamp", quantity=20, unit_price=850, amount=17000)],
    )
    monkeypatch.setattr(invoices.reader, "read_invoice", lambda *args: lamp)
    monkeypatch.setattr(invoices.agent, "decide_invoice", lambda *args: AiDecision(decision="approve", reason="Fine"))


def upload(name="bill.pdf", content=b"x"):
    return client.post("/api/invoices/review", files={"file": (name, content)})


def test_ai_is_wrong_when_it_approves_a_duplicate():
    first = upload().json()
    assert first["ai_was_right"] is True
    saved = client.post(f"/api/invoices/{first['id']}/decision", json={"decision": "approve"})
    assert saved.json()["human_decision"] == "approve"

    second = upload().json()
    assert second["correct_decision"] == "hold"
    assert second["ai_was_right"] is False


def test_unknown_case():
    assert client.post("/api/invoices/nope/decision", json={"decision": "hold"}).status_code == 404


def test_bad_uploads():
    assert upload("notes.txt").status_code == 415
    assert upload(content=b"").status_code == 400


def test_missing_key_gives_a_clear_error(monkeypatch):
    monkeypatch.undo()
    monkeypatch.delenv("SARVAM_API_KEY", raising=False)
    response = upload()
    assert response.status_code == 502
    assert "SARVAM_API_KEY" in response.json()["detail"]


def test_swagger_is_available():
    assert client.get("/docs").status_code == 200
