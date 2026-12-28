from fastapi import APIRouter

from app.api.invoices import get_case
from app.models import Trial
from app.services import court

router = APIRouter(prefix="/api/invoices", tags=["Courtroom"])


@router.post("/{case_id}/trial", response_model=Trial, summary="Put the AI's decision on trial")
def start_trial(case_id: str) -> Trial:
    return court.hold_trial(get_case(case_id))
