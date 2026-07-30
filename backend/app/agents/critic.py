"""
F8 — Critic / Verifier. Checks the drafted answer against gathered evidence.
Approves, or sends it back to the supervisor for revision (state["revisions"]
increments so the graph can still terminate via the step/revision cap).
"""
from pydantic import BaseModel, Field

from app.state import AgentState
from app.config import get_llm, settings, llm_text


class Verdict(BaseModel):
    ok: bool = Field(description="True if the answer is correct AND fully supported by the evidence.")
    reason: str = Field(description="Why it passed or failed — specific, so the supervisor can fix it.")


def _draft_answer(state: AgentState) -> str:
    """Generate node: drafts an answer from all gathered evidence."""
    llm = get_llm()
    evidence = "\n".join(state.get("documents", []))
    prompt = (
        f"Question: {state['question']}\n\n"
        f"Document evidence:\n{evidence or '(none)'}\n\n"
        f"SQL evidence: {state.get('sql_result') or '(none)'}\n"
        f"Code evidence: {state.get('code_result') or '(none)'}\n\n"
        "Write a clear, direct answer using ONLY the evidence above. If evidence is "
        "insufficient, say so explicitly rather than guessing."
    )
    return llm_text(llm.invoke(prompt))


def generate(state: AgentState) -> dict:
    answer = _draft_answer(state)
    return {"answer": answer, "steps": state["steps"] + ["generate"]}


def critic(state: AgentState) -> dict:
    llm = get_llm()
    verifier = llm.with_structured_output(Verdict)

    evidence = "\n".join(state.get("documents", []))
    prompt = (
        f"Question: {state['question']}\n"
        f"Evidence — docs: {evidence or '(none)'}\n"
        f"Evidence — SQL: {state.get('sql_result') or '(none)'}\n"
        f"Evidence — code: {state.get('code_result') or '(none)'}\n"
        f"Drafted answer: {state['answer']}\n\n"
        "Is this answer correct AND fully supported by the evidence above (no "
        "unsupported claims, no hallucinated numbers)? Be strict."
    )
    verdict = verifier.invoke(prompt)

    revisions = state.get("revisions", 0) + (0 if verdict.ok else 1)
    return {
        "revisions": revisions,
        "critic_reason": None if verdict.ok else verdict.reason,
        "steps": state["steps"] + [f"critic({'ok' if verdict.ok else 'revise'})"],
    }


def route_after_critic(state: AgentState) -> str:
    if state.get("critic_reason") is None:
        return "finish"
    if state.get("revisions", 0) >= settings.max_revisions:
        # cap hit — stop looping, ship the best answer we have rather than spin forever
        return "finish"
    return "revise"
