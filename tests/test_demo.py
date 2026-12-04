from core.demo import demo_scenario
from core.engine import resolve


def test_demo_scenario_produces_expected_decisions_and_suspect_dependency():
    stored = {}
    actions = []

    for candidate in demo_scenario():
        decision, changed = resolve(candidate, list(stored.values()))
        actions.append(decision.action)
        for memory in changed:
            stored[memory.id] = memory

    assert actions == ["add", "add", "coexist", "reject", "replace"]
    assert all(
        earlier.valid_from < later.valid_from
        for earlier, later in zip(demo_scenario(), demo_scenario()[1:])
    )
    assert next(m for m in stored.values() if m.subject == "Script X").status == "suspect"
    assert next(
        m for m in stored.values()
        if m.subject == "Server A" and m.context == "global" and m.value == "3.12"
    ).status == "current"