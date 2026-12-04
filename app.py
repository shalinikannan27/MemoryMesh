from dataclasses import asdict
from datetime import date

import streamlit as st
from dotenv import load_dotenv

from core.engine import resolve
from core.extractor import extract
from db import repo

load_dotenv()
st.set_page_config(page_title="MemoryMesh Domino", layout="wide")
st.title("MemoryMesh Domino")

with st.form("add"):
    text = st.text_input("New information", "Server A uses Python 3.10")
    source = st.text_input("Source", "ops-wiki")
    trust = st.slider("Source trust", 0.0, 1.0, 0.7)
    said_on = st.date_input("Date", date.today())
    submitted = st.form_submit_button("Remember")

if submitted and text.strip():
    try:
        existing = repo.load_memories()
        new = extract(text, source, trust, said_on, existing)
        decision, changed = resolve(new, existing)
        repo.save(changed, new.id, decision)
        st.success(f"{decision.action.upper()}: {decision.reason}")
    except Exception as e:
        st.error(f"Failed: {e}")

try:
    st.subheader("Memories")
    st.dataframe([asdict(m) for m in repo.load_memories()])
    st.subheader("Decision log")
    st.dataframe(repo.load_decisions())
except Exception as e:
    st.warning(f"Database not ready: {e}")
