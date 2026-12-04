"""Deterministic conflict rules. No LLM here, so every decision is explainable."""
from core.models import Decision, Memory

TRUST_GAP = 0.3


def _norm(s: str) -> str:
    return " ".join(s.lower().split())


def _same_key(a: Memory, b: Memory) -> bool:
    return _norm(a.subject) == _norm(b.subject) and _norm(a.attribute) == _norm(b.attribute)


def resolve(new: Memory, existing: list[Memory]) -> tuple[Decision, list[Memory]]:
    """Return the decision and every memory that must be saved."""
    same = [m for m in existing if _same_key(m, new) and m.status != "rejected"]
    if not same:
        return Decision("add", "No earlier memory for this fact."), [new]

    in_context = [m for m in same if _norm(m.context) == _norm(new.context)]
    if not in_context:
        return Decision("coexist", f"Different context ({new.context}).", same[0].id), [new]

    old = next((m for m in in_context if m.status in ("current", "suspect")), None)
    if old is None:
        return Decision("add", "No current value for this fact."), [new]

    if _norm(old.value) == _norm(new.value):
        if _norm(old.source) != _norm(new.source):
            old.confidence = min(1.0, old.confidence + 0.15)
        old.status = "current"
        return Decision("merge", "Same value confirmed again.", old.id), [old]

    if old.source_trust - new.source_trust >= TRUST_GAP - 1e-9:
        new.status = "rejected"
        return Decision("reject", "Contradicts a much more trusted source.", old.id), [new]

    if new.valid_from < old.valid_from:
        new.status, new.valid_to = "historical", old.valid_from
        return Decision("backfill", "Older information, stored as history.", old.id), [new]

    old.status, old.valid_to = "historical", new.valid_from
    return Decision("replace", f"{old.value} -> {new.value}", old.id), [old, new]
