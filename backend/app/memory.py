"""
F10 — Long-term memory. A vector store of past Q/A turns. Before the
supervisor runs, we pull the most relevant past turns in so follow-up
questions ("and the previous year?") can be answered with context.
"""
from app.ingestion import get_memory_store


def recall(question: str, k: int = 3) -> list[str]:
    store = get_memory_store()
    try:
        hits = store.similarity_search(question, k=k)
    except Exception:
        return []
    return [h.page_content for h in hits]


def remember(question: str, answer: str) -> None:
    store = get_memory_store()
    store.add_texts([f"Q: {question}\nA: {answer}"])


def load_memory_node(state: dict) -> dict:
    """Graph entry node: populate state['memory_context'] before routing starts."""
    ctx = recall(state["question"])
    return {"memory_context": ctx}
