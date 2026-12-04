# MemoryMesh: Conflict-Aware Long-Term AI Memory

MemoryMesh is a small Streamlit application for recording sourced facts that may change over time. Each memory has a subject, attribute, value, context, source, trust, confidence, validity interval, status, and optional dependencies. A deterministic resolver handles conflicting facts, and replaced facts remain available as history.

## Problem

Long-running AI workflows can reuse facts after they have become outdated or contradicted. Plain notes do not reliably preserve where a claim came from, which context it applies to, when it was valid, or which other claims depend on it.

## Solution

MemoryMesh combines structured memories with a small, explainable conflict engine. It records new facts through Gemini extraction, applies local decision rules, preserves historical values, and marks dependent facts suspect when a replacement makes their assumptions uncertain. The Ask view retrieves a limited set of relevant memories and sends only those to Gemini.

## Features

- Extract one structured fact from submitted text, with source, trust, context, and validity date supplied by the user or extraction prompt.
- Record add, merge, coexist, backfill, reject, modify, and replace decisions.
- **Cascading doubt:** preserve validity periods and mark transitive dependents suspect after a replacement; cycles are guarded during traversal.
- Re-verify a suspect memory by setting its status to current.
- Browse memory relationships, status colors, and decision links in the interactive graph.
- Filter memories by context and ask questions using keyword-ranked facts; global-context facts can serve as fallback.
- See the source and validity date in generated answers, the memories sent to Gemini, and a warning when those memories include suspect facts.
- Inspect memories valid on a selected date and review the decision log.
- Load a scripted demo after confirming that both database tables will be cleared.
- Retry Gemini requests for HTTP 429/503 errors, then try a configured fallback model.

## Architecture

```mermaid
flowchart TD
	User --> UI[Streamlit app]
	UI -->|new information| Extract[Fact extractor]
	Extract --> Gemini[Gemini client with retry and fallback]
	Extract --> Engine[Conflict resolver]
	Engine -->|changed memories and decision| Repo[PostgreSQL repository]
	Repo <--> DB[(PostgreSQL)]
	UI -->|question and context| Retrieval[Keyword retrieval]
	Retrieval -->|up to five memories| Gemini
	Gemini -->|answer with source/date prompt| UI
	Repo -->|memories and decisions| Graph[NetworkX and PyVis graph]
	Repo -->|validity intervals| Time[Time Travel view]
```

The Streamlit app coordinates the UI and calls the modules. `core.engine` contains deterministic conflict handling; `core.extractor` and `core.retrieval` use the shared Gemini wrapper in `core.gemini`; `db.repo` persists memories and decisions in PostgreSQL. The graph is rendered by `ui.graph` from loaded memory and decision records.

## Decision Rules

The resolver compares normalized subject and attribute, then context:

1. If there is no non-rejected memory with the same subject and attribute, add the new memory.
2. If the matching fact exists only in another context, coexist with it.
3. If there is no current or suspect value in the matching context, add the new value.
4. If the value is unchanged, merge it. A confirmation from a different source increases confidence by 0.15, capped at 1.0.
5. If the existing source trust exceeds the new source trust by at least 0.3, reject the contradiction.
6. If the new validity start date is earlier, store it as historical backfill ending at the existing value's start date.
7. If the new value starts with the existing value and adds characters, record a modify decision and keep both values in history without marking dependents suspect.
8. Otherwise, replace the existing value, close its validity interval at the new start date, and mark all reachable dependents suspect. A visited set prevents cycles from looping.

Trust rejection and backfill checks happen before the modify rule. Rejected facts are retained in the database but excluded from future conflict matching, retrieval, and the Time Travel view.

## Technology Stack

- Python 3.10 or later
- Streamlit for the application UI
- Google GenAI SDK for fact extraction and answers
- PostgreSQL with Psycopg for persistence
- NetworkX and PyVis for the relationship graph
- Pytest for tests

## Folder Structure

```text
app.py                  Streamlit entry point
core/engine.py          Deterministic conflict rules
core/extractor.py       Gemini-based fact extraction
core/gemini.py          Retry and fallback model handling
core/models.py          Memory and decision dataclasses
core/retrieval.py       Ranking and question answering
core/demo.py            Scripted demo memories
db/repo.py              PostgreSQL persistence
db/schema.sql           Database table definitions
ui/graph.py             NetworkX/PyVis graph rendering
tests/                  Resolver, retrieval, demo, and Gemini wrapper tests
```

## Setup

Install the requirements and prepare a PostgreSQL database:

```powershell
python -m pip install -r requirements.txt
```

Apply `db/schema.sql` to the target database. Set `DATABASE_URL` and `GEMINI_API_KEY` in the process environment or in a local dotenv file that is not committed. The app loads dotenv configuration on startup. `GEMINI_MODEL` optionally selects the primary model; `GEMINI_FALLBACK_MODEL` optionally selects the one-time fallback model and defaults to `gemini-3.5-flash`.

Start the app:

```powershell
python -m streamlit run app.py
```

## Demo Steps

1. Open the app and expand the sidebar controls if needed.
2. Select **Clear all memories and decisions**.
3. Select **Load demo**.
4. Inspect the Graph, Memories, and Decision Log tabs. The scenario records Server A on Python 3.10, a dependent Script X fact, a separate dev-context Python 3.11 fact, a rejected low-trust Python 3.8 claim, and a Python 3.12 replacement that makes Script X suspect.

Loading the demo truncates both database tables before inserting the scenario. It does not call Gemini.

## Limitations

- Retrieval uses token overlap over the question and each memory's subject, attribute, value, and raw text. It is not semantic or vector search.
- The resolver is deterministic and compares one matching current/suspect value per context; it does not infer domain-specific equivalence beyond normalized subject, attribute, context, and the prefix-based modify rule.
- Gemini is required for extraction and generated answers. The fallback model is attempted once after primary retries; failures produce a user-facing temporary-unavailability message.
- Source trust is supplied by the person adding a fact. Extracted confidence starts at that same trust value; confidence is not independently calibrated.
- The demo action is destructive to the connected database. Use it only when clearing those two tables is intended.
- The app has no user accounts or role-based UI. Database access uses the configured connection string, and the SQL schema enables row-level security for the public REST API.