"""
F3 — Retriever agent. RAG over the ingested document collection.
"""
from app.state import AgentState
from app.ingestion import get_vectorstore


def retriever_agent(state: AgentState) -> dict:
    vs = get_vectorstore()
    hits = vs.as_retriever(search_kwargs={"k": 4}).invoke(state["question"])
    new_docs = [f"[doc:{h.metadata.get('source', '?')}] {h.page_content}" for h in hits]
    return {
        "documents": state.get("documents", []) + new_docs,
        "steps": state["steps"] + ["retriever"],
    }
