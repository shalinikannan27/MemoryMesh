import json
import os
from datetime import date

from google import genai
from google.genai import types

from core.models import Memory

PROMPT = """Extract one fact from the statement as JSON with keys:
subject, attribute, value, context, valid_from (YYYY-MM-DD or null).
Use short lowercase snake_case for attribute (e.g. python_version).
context is the environment or scope, "global" if none is given.
The statement was made on {said_on}.
Reuse these existing subject/attribute pairs when they mean the same thing: {keys}
Statement: {text}"""


def extract(text: str, source: str, trust: float, said_on: date, existing: list[Memory]) -> Memory:
    keys = sorted({(m.subject, m.attribute) for m in existing})
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    res = client.models.generate_content(
        model=os.getenv("GEMINI_MODEL", "gemini-3.8-flash"),
        contents=PROMPT.format(keys=keys, text=text, said_on=said_on),
        config=types.GenerateContentConfig(response_mime_type="application/json"),
    )
    d = json.loads(res.text)
    return Memory(
        subject=d["subject"], attribute=d["attribute"], value=str(d["value"]),
        context=d.get("context") or "global",
        valid_from=date.fromisoformat(d["valid_from"]) if d.get("valid_from") else said_on,
        source=source, source_trust=trust, confidence=trust, raw_text=text,
    )
