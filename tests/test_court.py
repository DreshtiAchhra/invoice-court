import pytest

from app.models import AiDecision, Case, Check, Invoice
from app.services import court

GOOD = {n: "Evidence mein 50 chairs hain" for n in court.ORDER}


def case(ai="approve", correct="hold"):
    return Case(
        id="1", invoice=Invoice(vendor="Demo", total=70800, items=[dict(description="Chair", quantity=50, unit_price=1200)]),
        ai=AiDecision(decision=ai, reason=""), correct_decision=correct, ai_was_right=ai == correct,
        checks=[Check(name="purchase_order", passed=correct == "approve", message="billed for 50, but only 45 were ordered")],
    )


def test_good_script_is_used_and_code_gives_the_verdict(monkeypatch):
    monkeypatch.setattr(court, "ask_json", lambda *a, **k: GOOD)
    trial = court.hold_trial(case())
    assert [l.speaker for l in trial.lines] == ["finance", "manager", "finance", "manager", "judge"]
    assert trial.lines[0].text == GOOD["finance_1"]
    assert trial.backup_used is False
    assert trial.lines[-1].text.startswith("Faisla: AI se galti hui! Invoice ko hold")


@pytest.mark.parametrize("bad", [GOOD | {"judge": "Rs 99,999 ka scam!"}, GOOD | {"judge": ""}, {},
                                 GOOD | {"judge": "Yeh scam hai!"}, GOOD | {"judge": "manager_ending dekho"}])
def test_bad_scripts_use_the_backup(monkeypatch, bad):
    monkeypatch.setattr(court, "ask_json", lambda *a, **k: bad)
    assert court.hold_trial(case()).backup_used is True


def test_backup_numbers_come_from_the_evidence(monkeypatch):
    monkeypatch.setattr(court, "ask_json", lambda *a, **k: {})
    assert "45" in court.hold_trial(case()).lines[2].text


def test_judge_does_not_repeat_the_verdict(monkeypatch):
    script = GOOD | {"judge": "Faisla: AI se galti hui! Bill mein cheeni extra nahi chalti!"}
    monkeypatch.setattr(court, "ask_json", lambda *a, **k: script)
    verdict = court.hold_trial(case()).lines[-1].text
    assert verdict == "Faisla: AI se galti hui! Invoice ko hold karna chahiye. Bill mein cheeni extra nahi chalti!"


def test_finance_cannot_misstate_what_the_ai_did(monkeypatch):
    script = GOOD | {"finance_1": "Objection! AI ne approve kyun kiya?"}
    monkeypatch.setattr(court, "ask_json", lambda *a, **k: script)
    assert court.hold_trial(case(ai="hold")).backup_used is True
    assert court.hold_trial(case(ai="approve")).backup_used is False


def test_hundred_percent_is_only_a_phrase():
    assert court._numbers("100 percent sahi, 100% pakka") == set()
    assert court._numbers("100 chairs") == {100}
