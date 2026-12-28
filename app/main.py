from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from sarvamai.core.api_error import ApiError

from app.api.invoices import router as invoices_router
from app.api.trials import router as trials_router
from app.services.llm import SarvamError

load_dotenv()

app = FastAPI(title="Invoice Court", description="The AI approves the invoice. Then the AI goes on trial.")
app.include_router(invoices_router)
app.include_router(trials_router)


@app.exception_handler(SarvamError)
def sarvam_problem(request: Request, error: SarvamError) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, status_code=502)


@app.exception_handler(ApiError)
def sarvam_api_problem(request: Request, error: ApiError) -> JSONResponse:
    return JSONResponse({"detail": f"Sarvam returned an error (status {error.status_code})."}, status_code=502)


@app.exception_handler(ValidationError)
def unexpected_answer(request: Request, error: ValidationError) -> JSONResponse:
    return JSONResponse({"detail": "Sarvam's answer came back in an unexpected format."}, status_code=502)
