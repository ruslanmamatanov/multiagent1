"""
F4 — Web agent. Tavily search for questions outside the local document set.
Skips gracefully (no crash) if TAVILY_API_KEY isn't set — the project still
works end-to-end without it, per the "100% free, optional extras" design.
"""
from app.state import AgentState
from app.config import settings


def web_agent(state: AgentState) -> dict:
    if not settings.has_tavily_key:
        return {
            "documents": state.get("documents", [])
            + ["[web] skipped — no TAVILY_API_KEY configured"],
            "steps": state["steps"] + ["web(skipped-no-key)"],
        }

    from tavily import TavilyClient

    client = TavilyClient(api_key=settings.tavily_api_key)
    try:
        result = client.search(state["question"], max_results=4)
        hits = result.get("results", [])
    except Exception as e:  # network/quota errors shouldn't crash the graph
        return {
            "documents": state.get("documents", []) + [f"[web] error: {e}"],
            "steps": state["steps"] + ["web(error)"],
        }

    new_docs = [f"[web:{h.get('url', '?')}] {h.get('content', '')}" for h in hits]
    return {
        "documents": state.get("documents", []) + new_docs,
        "steps": state["steps"] + ["web"],
    }
