"""
F9 — Supervisor graph (wiring). Connects:

  load_memory -> supervisor -> {retriever|web|data|code} -> supervisor (loop)
  supervisor -> generate -> critic -> {finish | revise -> supervisor}

A recursion limit (config) plus the revision cap in critic.route_after_critic
guarantee the graph always terminates, matching Visual 1 in the guide.
"""
from langgraph.graph import StateGraph, END

from app.state import AgentState
from app.memory import load_memory_node, remember
from app.agents.retriever import retriever_agent
from app.agents.web import web_agent
from app.agents.data_sql import data_agent
from app.agents.code_agent import code_agent
from app.agents.supervisor import supervisor
from app.agents.critic import generate, critic, route_after_critic


def build_graph():
    g = StateGraph(AgentState)

    g.add_node("load_memory", load_memory_node)
    g.add_node("supervisor", supervisor)
    g.add_node("retriever", retriever_agent)
    g.add_node("web", web_agent)
    g.add_node("data", data_agent)
    g.add_node("code", code_agent)
    g.add_node("generate", generate)
    g.add_node("critic", critic)

    g.set_entry_point("load_memory")
    g.add_edge("load_memory", "supervisor")

    g.add_conditional_edges(
        "supervisor",
        lambda s: s["plan"],
        {
            "retriever": "retriever",
            "web": "web",
            "data": "data",
            "code": "code",
            "finish": "generate",
        },
    )

    for agent_name in ["retriever", "web", "data", "code"]:
        g.add_edge(agent_name, "supervisor")

    g.add_edge("generate", "critic")
    g.add_conditional_edges(
        "critic",
        route_after_critic,
        {"finish": END, "revise": "supervisor"},
    )

    return g.compile()


_app = None


def get_app():
    global _app
    if _app is None:
        _app = build_graph()
    return _app


def ask(question: str, recursion_limit: int = 40) -> AgentState:
    """Run one full question through the graph and persist the turn to memory (F10)."""
    from app.state import new_state

    app = get_app()
    final_state = app.invoke(
        new_state(question), config={"recursion_limit": recursion_limit}
    )
    remember(question, final_state["answer"])
    return final_state


if __name__ == "__main__":
    import sys

    q = " ".join(sys.argv[1:]) or "How many customers have churned in APAC, and why?"
    try:
        result = ask(q)
        print("STEPS:", " -> ".join(result["steps"]))
        print("\nANSWER:\n", result["answer"])
    except Exception as e:
        print(f"\n[graph run failed: {e}]")
        raise
