"""
F6 — Code agent. Writes Python for calculations/aggregation, runs it in a
sandboxed subprocess with a hard timeout — never `exec()`'d in-process.

This is not a hardened multi-tenant sandbox (that would need containers /
gVisor / nsjail), but it is meaningfully safer than PythonREPLTool's
in-process exec: separate process, wall-clock timeout, no network env vars
inherited, output size capped, and process killed on timeout.
"""
import subprocess
import sys
import tempfile
import os
from pathlib import Path

from app.state import AgentState
from app.config import get_llm, llm_text

TIMEOUT_SECONDS = 8
MAX_OUTPUT_CHARS = 4000


def _run_sandboxed(code: str) -> str:
    with tempfile.TemporaryDirectory() as tmp:
        script_path = Path(tmp) / "snippet.py"
        script_path.write_text(code)

        env = {"PATH": os.environ.get("PATH", "")}  # minimal env, no API keys leaked in

        try:
            proc = subprocess.run(
                [sys.executable, str(script_path)],
                cwd=tmp,
                capture_output=True,
                text=True,
                timeout=TIMEOUT_SECONDS,
                env=env,
            )
        except subprocess.TimeoutExpired:
            return f"[code agent] execution timed out after {TIMEOUT_SECONDS}s"

        out = (proc.stdout or "").strip()
        err = (proc.stderr or "").strip()
        if proc.returncode != 0:
            return f"[code agent] error:\n{err[-MAX_OUTPUT_CHARS:]}"
        return out[-MAX_OUTPUT_CHARS:] if out else "(no output — the snippet didn't print() anything)"


def code_agent(state: AgentState) -> dict:
    llm = get_llm()
    prompt = (
        f"Write a short, self-contained Python 3 script (standard library only, "
        f"plus math if needed) that computes the answer to this question and "
        f"prints ONLY the final result with print(). No comments, no markdown fences.\n\n"
        f"Question: {state['question']}"
    )
    code = llm_text(llm.invoke(prompt))
    code = code.strip()
    if code.startswith("```"):
        code = code.strip("`")
        code = code[2:] if code.lower().startswith("python") else code

    result = _run_sandboxed(code)

    return {
        "code_result": f"Code:\n{code}\n→ Output: {result}",
        "steps": state["steps"] + ["code"],
    }
