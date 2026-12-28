# Invoice Court

**The AI is on trial.** An AI agent reads a business invoice and decides to approve or hold it.
A Finance Executive and a Manager then argue about whether the AI got it right.

Built for the Sarvam Year-End Hackathon 2026.

## Status

- [x] Made-up sample invoices and purchase orders
- [x] Checks for totals, GST, quantities, prices and duplicates
- [x] Invoice reader using Sarvam Document AI, tested live on both sample invoices
- [x] The AI makes its own decision with Sarvam 105B, the checks judge it, and a person has the final say
- [x] The Hinglish courtroom argument, written by Sarvam 105B with the verdict decided by code
- [ ] Spoken voices (Bulbul)
- [ ] Web page

## Run it

    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    copy .env.example .env
    uvicorn app.main:app --reload

Put your Sarvam API key in `.env`, then open http://127.0.0.1:8000/docs for the Swagger page.

Run the tests with `python -m pytest`.

All companies, invoices and GST numbers in `samples/` are made up.
