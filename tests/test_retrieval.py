from datetime import date

from core.models import Memory
from core.retrieval import retrieve


def memory(
    value,
    *,
    context="global",
    confidence=0.5,
    status="current",
    attribute="python_version",
):
    return Memory(
        subject="Server A",
        attribute=attribute,
        value=value,
        source="ops-wiki",
        raw_text=value,
        context=context,
        confidence=confidence,
        valid_from=date(2026, 1, 1),
        status=status,
    )


def test_retrieve_ranks_overlap_then_context_then_confidence():
    exact_low_confidence = memory("3.11", context="dev", confidence=0.2)
    exact_high_confidence = memory("3.12", context="dev", confidence=0.9)
    global_memory = memory("3.10", confidence=1.0)
    other_context = memory("3.9", context="prod", confidence=1.0)
    rejected = memory("3.8", context="dev", confidence=1.0, status="rejected")

    results = retrieve(
        "Server A Python version",
        [exact_low_confidence, global_memory, other_context, rejected, exact_high_confidence],
        context="dev",
    )

    assert results == [exact_high_confidence, exact_low_confidence, global_memory]


def test_retrieve_prioritizes_keyword_overlap_before_context_and_confidence():
    exact_context = memory("runtime", context="dev", confidence=1.0, attribute="runtime")
    global_match = memory("Python 3.10", confidence=0.4)

    results = retrieve("Server A Python version", [exact_context, global_match], context="dev")

    assert results == [global_match, exact_context]


def test_retrieve_respects_limit_and_ignores_empty_or_unmatched_queries():
    memories = [memory("3.10"), memory("3.11")]

    assert retrieve("python", memories, limit=1) == [memories[0]]
    assert retrieve("   ", memories) == []
    assert retrieve("database", memories) == []