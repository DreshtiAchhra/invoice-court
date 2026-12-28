from dotenv import load_dotenv
from fastapi import FastAPI

from app.api.invoices import router as invoices_router

load_dotenv()

app = FastAPI(title="Invoice Court", description="The AI approves the invoice. Then the AI goes on trial.")
app.include_router(invoices_router)
