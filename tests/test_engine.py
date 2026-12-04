from datetime import date

from core.engine import resolve
from core.models import Memory


def mem(value, day=1, trust=0.7, context="global"):
    return Memory("Server A", "python_version", value, "wiki", value,
                  context=context, source_trust=trust, valid_from=date(2026, 1, day))


def run(old, new):
    return resolve(new, [old])[0].action


def test_actions():
    assert run(mem("3.10"), mem("3.12", 5)) == "replace"
    assert run(mem("3.10"), mem("3.10", 5)) == "merge"
    assert run(mem("3.10"), mem("3.12", 5, context="dev")) == "coexist"
    assert run(mem("3.10", trust=0.9), mem("3.12", 5, trust=0.3)) == "reject"
    assert run(mem("3.12", 9), mem("3.10", 2)) == "backfill"


def test_replace_marks_direct_and_indirect_dependents_suspect_with_cycles():
    old = mem("3.10")
    direct = mem("uses Python 3.10", 2)
    indirect = mem("deploys Server A", 3)
    unrelated = mem("unrelated", 4)
    direct.depends_on = [old.id]
    indirect.depends_on = [direct.id]
    old.depends_on = [indirect.id]
    new = mem("3.12", 5)

    decision, changed = resolve(new, [old, direct, indirect, unrelated])

    assert decision.action == "replace"
    assert {memory.id for memory in changed} == {old.id, new.id, direct.id, indirect.id}
    assert old.status == "historical"
    assert direct.status == indirect.status == "suspect"
    assert unrelated.status == "current"


def test_modify_keeps_history_without_cascading():
    old = mem("Python 3.10")
    dependent = mem("uses Python 3.10", 2)
    dependent.depends_on = [old.id]
    new = mem("Python 3.10 with async support", 5)

    decision, changed = resolve(new, [old, dependent])

    assert decision.action == "modify"
    assert old.status == "historical"
    assert old.valid_to == date(2026, 1, 5)
    assert dependent.status == "current"
    assert changed == [old, new]


def test_trust_and_date_checks_precede_modify():
    trusted = mem("Python 3.10", trust=0.9)
    assert run(trusted, mem("Python 3.10 with async support", 5, trust=0.3)) == "reject"

    newer = mem("Python 3.10", day=9)
    assert run(newer, mem("Python 3.10 with async support", day=2)) == "backfill"
