from datetime import date

from core.models import Memory


def demo_scenario() -> list[Memory]:
    server = Memory(
        subject="Server A",
        attribute="python_version",
        value="3.10",
        context="global",
        source="ops-wiki",
        source_trust=0.9,
        confidence=0.9,
        raw_text="Server A uses Python 3.10",
        valid_from=date(2026, 1, 1),
    )
    script = Memory(
        subject="Script X",
        attribute="works_on",
        value="Server A",
        context="global",
        source="script-catalog",
        source_trust=0.91,
        confidence=0.91,
        raw_text="Script X works on Server A",
        valid_from=date(2026, 1, 2),
        depends_on=[server.id],
    )
    dev_version = Memory(
        subject="Server A",
        attribute="python_version",
        value="3.11",
        context="dev",
        source="dev-notes",
        source_trust=0.92,
        confidence=0.92,
        raw_text="Server A dev context uses Python 3.11",
        valid_from=date(2026, 1, 3),
    )
    low_trust_claim = Memory(
        subject="Server A",
        attribute="python_version",
        value="3.8",
        context="global",
        source="team-chat",
        source_trust=0.1,
        confidence=0.1,
        raw_text="Chat claims Server A uses Python 3.8",
        valid_from=date(2026, 1, 4),
    )
    migration = Memory(
        subject="Server A",
        attribute="python_version",
        value="3.12",
        context="global",
        source="migration-record",
        source_trust=0.95,
        confidence=0.95,
        raw_text="Server A migrates to Python 3.12",
        valid_from=date(2026, 1, 5),
    )
    return [server, script, dev_version, low_trust_claim, migration]