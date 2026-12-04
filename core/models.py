from dataclasses import dataclass, field
from datetime import date
from uuid import uuid4


@dataclass
class Memory:
    subject: str
    attribute: str
    value: str
    source: str
    raw_text: str
    context: str = "global"
    source_trust: float = 0.5
    confidence: float = 0.5
    valid_from: date = field(default_factory=date.today)
    valid_to: date | None = None
    status: str = "current"
    depends_on: list[str] = field(default_factory=list)
    id: str = field(default_factory=lambda: str(uuid4()))


@dataclass
class Decision:
    action: str  # add | merge | replace | coexist | backfill | reject
    reason: str
    old_id: str | None = None
