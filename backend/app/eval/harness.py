"""
F11 — Evaluation harness. Runs the graph over a fixed test set and scores it
two ways:
  1. RAGAS metrics (faithfulness, answer relevancy, context precision) —
     needs at least the retrieved `documents` as "contexts".
  2. LLM-as-judge — scores each answer 1-5 against a reference answer.

Also supports an ablation: run "with critic" vs "critic disabled" so the
required-visuals metrics table (with vs without critic) can be produced.

Usage:
    python -m app.eval.harness              # full run, with critic
    python -m app.eval.harness --no-critic   # ablation run
"""
import argparse
import json
from pathlib import Path
from pydantic import BaseModel, Field

from app.graph import get_app
from app.state import new_state
from app.config import get_llm

TESTSET_PATH = Path(__file__).parent / "testset.json"


class JudgeScore(BaseModel):
    score: int = Field(description="1-5, how well the answer matches the reference in content and correctness.")
    justification: str


def llm_judge(question: str, answer: str, reference: str) -> JudgeScore:
    llm = get_llm()
    judge = llm.with_structured_output(JudgeScore)
    prompt = (
        f"Question: {question}\n"
        f"Reference answer: {reference}\n"
        f"Candidate answer: {answer}\n\n"
        "Score the candidate answer 1-5 for factual correctness and coverage "
        "relative to the reference. 5 = fully correct and complete, "
        "1 = wrong or unsupported."
    )
    return judge.invoke(prompt)


def run_ragas(records: list[dict]):
    """records: list of {question, answer, contexts, reference}"""
    try:
        from ragas import evaluate
        from ragas.metrics import faithfulness, answer_relevancy, context_precision
        from datasets import Dataset
    except ImportError:
        print("ragas/datasets not installed — skipping RAGAS metrics. "
              "Install with: pip install -r requirements-eval.txt")
        return None

    ds = Dataset.from_list(
        [
            {
                "question": r["question"],
                "answer": r["answer"],
                "contexts": r["contexts"] or ["(no retrieved context)"],
                "reference": r["reference"],
            }
            for r in records
        ]
    )
    result = evaluate(ds, metrics=[faithfulness, answer_relevancy, context_precision])
    return result


def run_harness(disable_critic: bool = False, recursion_limit: int = 25):
    app = get_app()
    testset = json.loads(TESTSET_PATH.read_text())

    records = []
    judge_scores = []

    for item in testset:
        state = new_state(item["question"])
        config = {"recursion_limit": recursion_limit}
        if disable_critic:
            # ablation: cap revisions at 0 so critic always "approves" on first pass
            state["revisions"] = 10 ** 6
        final = app.invoke(state, config=config)

        contexts = [d for d in final.get("documents", []) if not d.startswith("[web] skipped")]
        records.append(
            {
                "question": item["question"],
                "answer": final["answer"],
                "contexts": contexts,
                "reference": item["reference"],
            }
        )
        js = llm_judge(item["question"], final["answer"], item["reference"])
        judge_scores.append(js.score)

    ragas_result = run_ragas(records)

    avg_judge = sum(judge_scores) / len(judge_scores) if judge_scores else 0.0

    print(f"\n=== Evaluation ({'critic disabled' if disable_critic else 'critic enabled'}) "
          f"— {len(testset)} questions ===")
    print(f"LLM-judge average score (1-5): {avg_judge:.2f}")
    if ragas_result is not None:
        print("RAGAS metrics:")
        print(ragas_result)
    else:
        print("RAGAS metrics: (skipped, package not installed)")

    return {"judge_avg": avg_judge, "ragas": ragas_result, "n": len(testset)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-critic", action="store_true")
    args = parser.parse_args()
    run_harness(disable_critic=args.no_critic)
