from html import escape

import networkx as nx
import streamlit as st
import streamlit.components.v1 as components
from pyvis.network import Network

from core.models import Memory

STATUS_COLORS = {
    "current": "#2e8b57",
    "historical": "#8a8f98",
    "suspect": "#e0b42b",
    "rejected": "#c74440",
}


def _memory_title(memory: Memory) -> str:
    valid_to = memory.valid_to.isoformat() if memory.valid_to else "open"
    return "<br>".join(
        (
            f"Source: {escape(memory.source)}",
            f"Trust: {memory.source_trust:.2f}",
            f"Confidence: {memory.confidence:.2f}",
            f"Valid: {memory.valid_from.isoformat()} to {valid_to}",
        )
    )


def render_graph(memories: list[Memory], decisions: list[dict]) -> None:
    graph = nx.MultiDiGraph()
    for memory in memories:
        graph.add_node(
            memory.id,
            label=f"{memory.subject}.{memory.attribute}\n{memory.value}",
            title=_memory_title(memory),
            color=STATUS_COLORS.get(memory.status, "#8a8f98"),
        )

    memory_ids = set(graph.nodes)
    for memory in memories:
        for dependency_id in memory.depends_on:
            if dependency_id in memory_ids:
                graph.add_edge(dependency_id, memory.id, label="depends_on", title="depends_on")

    for decision in decisions:
        old_id = str(decision["old_id"]) if decision.get("old_id") else None
        new_id = str(decision["new_id"]) if decision.get("new_id") else None
        if old_id in memory_ids and new_id in memory_ids:
            action = escape(decision["action"])
            graph.add_edge(old_id, new_id, label=action, title=action)

    if not graph.nodes:
        st.info("No memories to display yet.")
        return

    network = Network(height="620px", width="100%", directed=True, cdn_resources="in_line")
    for node_id, attributes in graph.nodes(data=True):
        network.add_node(node_id, **attributes)
    for source, target, _key, attributes in graph.edges(keys=True, data=True):
        network.add_edge(source, target, **attributes)
    components.html(network.generate_html(), height=640, scrolling=True)