"""One small helper for asking Sarvam 105B a question and getting JSON back."""
import json
import os

from sarvamai import SarvamAI


class SarvamError(Exception):
    """A problem we can explain to the user."""


def client() -> SarvamAI:
    key = os.getenv("SARVAM_API_KEY")
    if not key:
        raise SarvamError("SARVAM_API_KEY is missing. Add it to the .env file.")
    return SarvamAI(api_subscription_key=key, timeout=60)


def ask_json(system: str, data: dict, schema: dict, temperature: float) -> dict:
    response = client().chat.completions_v2(
        model="sarvam-105b",
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": json.dumps(data, ensure_ascii=False)},
        ],
        response_format={"type": "json_schema", "json_schema": {"name": "answer", "strict": True, "schema": schema}},
        reasoning_effort="none",
        temperature=temperature,
        max_tokens=1000,
    )
    try:
        answer = json.loads(response.choices[0].message.content)
    except (TypeError, ValueError, IndexError) as error:
        raise SarvamError("Sarvam 105B sent an unreadable answer. Please try again.") from error
    if not isinstance(answer, dict):
        raise SarvamError("Sarvam 105B sent an unreadable answer. Please try again.")
    return answer
