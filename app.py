from datetime import date

import streamlit as st
from dotenv import load_dotenv

from core.engine import resolve
from core.demo import demo_scenario
from core.extractor import extract
from core.retrieval import answer_question, retrieve
from db import repo
from ui.graph import STATUS_COLORS, render_graph


def memory_rows(memories):
    return [
        {
            "Subject": memory.subject,
            "Attribute": memory.attribute,
            "Value": memory.value,
            "Context": memory.context,
            "Status": memory.status,
            "Source": memory.source,
            "Trust": memory.source_trust,
            "Confidence": memory.confidence,
            "Valid from": memory.valid_from,
            "Valid to": memory.valid_to,
            "Dependencies": len(memory.depends_on),
        }
        for memory in memories
    ]


def decision_rows(decisions):
    return [
        {
            "Action": decision["action"],
            "Reason": decision["reason"],
            "Recorded at": decision["created_at"],
        }
        for decision in decisions
    ]

load_dotenv()
st.set_page_config(page_title="MemoryMesh: Conflict-Aware Long-Term AI Memory", layout="wide")
st.title("MemoryMesh: Conflict-Aware Long-Term AI Memory")

try:
    existing = repo.load_memories()
    decisions = repo.load_decisions()
    database_error = None
except Exception as e:
    existing = []
    decisions = []
    database_error = e

demo_notice = None
add_notice = None
add_error = None

with st.sidebar:
    st.header("Scenario")
    confirm_demo = st.checkbox(
        "Clear all memories and decisions",
        key="confirm-demo-clear",
        disabled=database_error is not None,
    )
    load_demo = st.button(
        "Load demo",
        disabled=database_error is not None or not confirm_demo,
        key="load-demo",
        use_container_width=True,
    )

if load_demo:
    try:
        repo.clear_all()
        for demo_memory in demo_scenario():
            demo_existing = repo.load_memories()
            decision, changed = resolve(demo_memory, demo_existing)
            repo.save(changed, demo_memory.id, decision)
        existing = repo.load_memories()
        decisions = repo.load_decisions()
        demo_notice = "Demo scenario loaded."
    except Exception as e:
        add_error = f"Could not load demo: {e}"

current_memories = [memory for memory in existing if memory.status == "current"]
dependency_options = {
    f"{memory.subject} / {memory.attribute}: {memory.value} ({memory.context}, {memory.id[:8]})": memory.id
    for memory in current_memories
}

with st.sidebar:
    st.divider()
    st.header("Add memory")
    with st.form("add"):
        text = st.text_input("New information", "Server A uses Python 3.10")
        source = st.text_input("Source", "ops-wiki")
        trust = st.slider("Source trust", 0.0, 1.0, 0.7)
        said_on = st.date_input("Date", date.today())
        selected_dependencies = st.multiselect("Depends on", list(dependency_options))
        submitted = st.form_submit_button("Remember", disabled=database_error is not None)

if submitted and text.strip():
    try:
        new = extract(text, source, trust, said_on, existing)
        new.depends_on = [dependency_options[label] for label in selected_dependencies]
        decision, changed = resolve(new, existing)
        repo.save(changed, new.id, decision)
        add_notice = f"{decision.action.upper()}: {decision.reason}"
        existing = repo.load_memories()
        decisions = repo.load_decisions()
    except Exception as e:
        add_error = f"Failed: {e}"

st.caption("Conflict-aware memory for long-running AI workflows")
if demo_notice:
    st.success(demo_notice)
if add_notice:
    st.success(add_notice)
if add_error:
    st.error(add_error)
if database_error is not None:
    st.warning(f"Database not ready: {database_error}")

status_counts = {
    status: sum(memory.status == status for memory in existing)
    for status in ("current", "historical", "suspect", "rejected")
}
metric_columns = st.columns(4)
for column, status in zip(metric_columns, status_counts):
    column.metric(status.title(), status_counts[status])

legend_columns = st.columns(4)
for column, status in zip(legend_columns, status_counts):
    column.markdown(
        f'<span style="color:{STATUS_COLORS[status]};font-weight:600">&#9632; {status.title()}</span>',
        unsafe_allow_html=True,
    )

graph_tab, memories_tab, ask_tab, time_tab, decisions_tab = st.tabs(
    ["Graph", "Memories", "Ask", "Time Travel", "Decision Log"]
)

with graph_tab:
    render_graph(existing, decisions)

with memories_tab:
    st.dataframe(memory_rows(existing), use_container_width=True, hide_index=True)
    suspects = [memory for memory in existing if memory.status == "suspect"]
    if suspects:
        st.subheader("Cascading doubt")
        for memory in suspects:
            label, action = st.columns([5, 1])
            label.write(f"{memory.subject} / {memory.attribute}: {memory.value}")
            if action.button("Re-verify", key=f"reverify-{memory.id}"):
                repo.reverify(memory.id)
                st.rerun()

with ask_tab:
    contexts = sorted({memory.context for memory in existing if memory.status != "rejected"})
    with st.form("ask"):
        question = st.text_input("Question about your memories")
        selected_context = st.selectbox("Context filter", ["Any context", *contexts])
        ask_submitted = st.form_submit_button("Ask", disabled=database_error is not None)

    if ask_submitted and question.strip():
        used_memories = retrieve(
            question,
            existing,
            context=None if selected_context == "Any context" else selected_context,
        )
        if not used_memories:
            st.info("No matching memories found.")
        else:
            if any(memory.status == "suspect" for memory in used_memories):
                st.warning("This answer uses suspect facts. Verify them before relying on the answer.")
            with st.expander("Memories used", expanded=True):
                st.dataframe(memory_rows(used_memories), use_container_width=True, hide_index=True)
            try:
                st.markdown(answer_question(question, used_memories))
            except Exception as e:
                st.error(str(e))

with time_tab:
    belief_date = st.date_input("Believed on", date.today(), key="belief_date")
    believed = [
        memory for memory in existing
        if memory.status != "rejected"
        and memory.valid_from <= belief_date
        and (memory.valid_to is None or belief_date < memory.valid_to)
    ]
    st.dataframe(memory_rows(believed), use_container_width=True, hide_index=True)

with decisions_tab:
    st.dataframe(decision_rows(decisions), use_container_width=True, hide_index=True)
