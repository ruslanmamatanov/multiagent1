"""
F7 — Supervisor / Router. Reads the question + what's been collected so far
and decides which specialist runs next, or that the answer is ready to draft.

Guarantees termination two ways: (1) the prompt explicitly tells the LLM
which specialists already ran so it stops re-calling ones that already
returned evidence, and (2) a hard cap (settings.max_supervisor_steps) forces
'finish' once that many specialist hops have happened, regardless of what
the LLM would otherwise choose.
"""
from typing import Literal
from pydantic import BaseModel, Field

from app.state import AgentState
from app.config import get_llm, settings

_SPECIALISTS = {"retriever", "web", "data(sql)", "code"}


class Route(BaseModel):
    next: Literal["retriever", "web", "data", "code", "finish"] = Field(
        description="Which agent should run next, or 'finish' if enough evidence is gathered."
    )
    reasoning: str = Field(description="One short sentence explaining the choice.")


def supervisor(state: AgentState) -> dict:
    steps = state["steps"]
    specialist_calls = [s for s in steps if s in _SPECIALISTS]

    # Hard safety cap — guarantees the graph always terminates.
    if len(specialist_calls) >= settings.max_supervisor_steps:
        return {
            "plan": "finish",
            "steps": steps + ["supervisor→finish(step-cap)"],
        }

    llm = get_llm()
    router = llm.with_structured_output(Route)

    memory_ctx = "\n".join(state.get("memory_context", [])) or "(none)"
    already_called = ", ".join(specialist_calls) or "(none yet)"
    evidence_summary = (
        f"Docs collected: {len(state.get('documents', []))}\n"
        f"SQL result: {state.get('sql_result') or '(none)'}\n"
        f"Code result: {state.get('code_result') or '(none)'}\n"
    )

    prompt = (
        "You are the supervisor of a multi-agent analyst team with four specialists:\n"
        "- retriever: search internal documents (qualitative context, reports, policies)\n"
        "- web: live web search (for anything outside internal docs/DB)\n"
        "- data: text-to-SQL over the company database (counts, sums, averages, filters)\n"
        "- code: run Python for calculations not directly answerable by SQL\n\n"
        f"Relevant memory from earlier turns:\n{memory_ctx}\n\n"
        f"Question: {state['question']}\n"
        f"Specialists already called this turn: {already_called}\n"
        f"{evidence_summary}\n"
        f"Critic feedback (if this is a revision): {state.get('critic_reason') or '(none)'}\n\n"
        "Decide the single best next agent. IMPORTANT: do not re-call a specialist "
        "that's already in the 'already called' list unless the critic feedback "
        "specifically says its result was wrong — if it already ran and returned "
        "something (even an error), treat that as answered and move on or finish. "
        "Only pick 'finish' once you have enough evidence to answer fully and "
        "correctly. Prefer 'data' for numeric/aggregate questions, 'retriever' for "
        "'why'/policy/context questions, 'code' for computed math over "
        "already-gathered numbers, and 'web' only for things not in our docs/DB."
    )

    decision = router.invoke(prompt)
    return {
        "plan": decision.next,
        "steps": steps + [f"supervisor→{decision.next}"],
    }
