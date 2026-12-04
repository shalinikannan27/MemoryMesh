import os
import re

from google import genai

from core.gemini import generate_with_fallback
from core.models import Memory

ANSWER_PROMPT = """Answer the question using only the supplied memories.
Cite factual claims with the memory source and valid-from date in the form [source, YYYY-MM-DD].
Clearly qualify any fact marked suspect and do not present it as verified.

Question: {question}
Memories:
{memories}
"""


def _tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.casefold().replace("_", " ")))


def retrieve(
    question: str,
    memories: list[Memory],
    context: str | None = None,
    limit: int = 5,
) -> list[Memory]:
    """Rank non-rejected memories by keyword overlap, context, then confidence."""
    keywords = _tokens(question)
    if not keywords or limit <= 0:
        return []

    selected_context = context.casefold() if context else None
    ranked = []
    for position, memory in enumerate(memories):
        if memory.status == "rejected":
            continue

        memory_context = memory.context.casefold()
        if selected_context and memory_context not in (selected_context, "global"):
            continue

        searchable = " ".join(
            (memory.subject, memory.attribute, memory.value, memory.raw_text)
        )
        overlap = len(keywords & _tokens(searchable))
        if not overlap:
            continue

        context_match = int(bool(selected_context) and memory_context == selected_context)
        ranked.append(((-overlap, -context_match, -memory.confidence, position), memory))

    ranked.sort(key=lambda item: item[0])
    return [memory for _score, memory in ranked[:limit]]


def answer_question(question: str, memories: list[Memory]) -> str:
    """Ask Gemini using only the already-ranked memories supplied by the caller."""
    memory_text = "\n".join(
        f"- {memory.subject} {memory.attribute} = {memory.value}; "
        f"context={memory.context}; source={memory.source}; "
        f"valid_from={memory.valid_from.isoformat()}; status={memory.status}; "
        f"confidence={memory.confidence:.2f}"
        for memory in memories
    )
    prompt = ANSWER_PROMPT.format(question=question, memories=memory_text)
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    response = generate_with_fallback(client, contents=prompt)
    return (response.text or "I couldn't form an answer from those memories.").strip()