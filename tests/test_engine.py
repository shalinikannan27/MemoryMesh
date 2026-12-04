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
