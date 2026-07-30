"""
F1 — Shared state. Every node in the graph reads and writes this same object.
No shared state = no collaboration between agents.
"""
from typing import TypedDict, List, Optional


class AgentState(TypedDict, total=False):
    # input
    question: str

    # supervisor's routing decision for this hop
    plan: str

    # evidence gathered by specialists (accumulates across hops)
    documents: List[str]
    sql_result: Optional[str]
    code_result: Optional[str]

    # memory context pulled in before the supervisor runs (F10)
    memory_context: List[str]

    # final drafted / approved answer
    answer: str

    # trace of every node visited, e.g. ["supervisor→data", "data(sql)", ...]
    steps: List[str]

    # how many times the critic has sent the answer back for revision
    revisions: int

    # critic's most recent reasoning, fed back to the supervisor on revise
    critic_reason: Optional[str]


def new_state(question: str) -> AgentState:
    return AgentState(
        question=question,
        plan="",
        documents=[],
        sql_result=None,
        code_result=None,
        memory_context=[],
        answer="",
        steps=[],
        revisions=0,
        critic_reason=None,
    )
