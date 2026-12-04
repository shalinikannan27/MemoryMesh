import os
from dataclasses import asdict, fields

import psycopg
from psycopg.rows import dict_row

from core.models import Decision, Memory

COLS = [f.name for f in fields(Memory)]


def _conn():
    return psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row, prepare_threshold=None)


def load_memories() -> list[Memory]:
    with _conn() as c:
        rows = c.execute(f"select {','.join(COLS)} from memories order by created_at").fetchall()
    for r in rows:
        r["id"] = str(r["id"])
        r["depends_on"] = [str(x) for x in r["depends_on"]]
    return [Memory(**r) for r in rows]


def save(changed: list[Memory], new_id: str, decision: Decision) -> None:
    marks = ",".join("%s::uuid[]" if c == "depends_on" else "%s" for c in COLS)
    updates = ",".join(f"{c}=excluded.{c}" for c in COLS if c != "id")
    sql = f"insert into memories ({','.join(COLS)}) values ({marks}) on conflict (id) do update set {updates}"
    with _conn() as c:
        for m in changed:
            d = asdict(m)
            c.execute(sql, [d[k] for k in COLS])
        stored = new_id if any(m.id == new_id for m in changed) else None
        c.execute(
            "insert into decisions (new_id, old_id, action, reason) values (%s,%s,%s,%s)",
            (stored, decision.old_id, decision.action, decision.reason),
        )


def load_decisions() -> list[dict]:
    with _conn() as c:
        return c.execute(
            "select old_id, new_id, action, reason, created_at from decisions order by id desc"
        ).fetchall()


def reverify(memory_id: str) -> None:
    with _conn() as c:
        c.execute(
            "update memories set status='current' where id=%s and status='suspect'",
            (memory_id,),
        )


def clear_all() -> None:
    with _conn() as c:
        c.execute("truncate table decisions, memories restart identity")
