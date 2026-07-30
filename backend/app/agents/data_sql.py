"""
F5 — Data agent (text-to-SQL). Writes a SQL query from the question, runs it
against a read-only SQLite connection, returns the query + result.

Read-only guard: only SELECT statements are ever executed. Anything else
(INSERT/UPDATE/DELETE/DROP/ALTER/ATTACH/PRAGMA writes, etc.) is rejected
before it reaches the database.
"""
import re
import sqlite3
from pathlib import Path
from functools import lru_cache

from langchain_community.utilities import SQLDatabase

from app.state import AgentState
from app.config import settings, get_llm, llm_text

DB_PATH = Path(__file__).resolve().parent.parent.parent / settings.sql_db_path

# Anything that isn't a single, simple SELECT is rejected.
_FORBIDDEN = re.compile(
    r"\b(insert|update|delete|drop|alter|create|attach|detach|pragma|replace|truncate)\b",
    re.IGNORECASE,
)


class NotReadOnlyError(ValueError):
    pass


def _validate_select(sql: str) -> str:
    sql = sql.strip().strip("`").strip()
    # strip a leading ```sql fenced block if the model added one
    sql = re.sub(r"^```sql|```$", "", sql, flags=re.IGNORECASE).strip()
    if not sql.lower().startswith("select"):
        raise NotReadOnlyError(f"Rejected non-SELECT query: {sql[:80]}")
    if _FORBIDDEN.search(sql):
        raise NotReadOnlyError(f"Rejected query containing forbidden keyword: {sql[:80]}")
    if ";" in sql.strip().rstrip(";"):
        # disallow stacked statements (a; b)
        raise NotReadOnlyError("Rejected stacked/multiple statements")
    return sql


@lru_cache
def _get_db() -> SQLDatabase:
    # Open the underlying sqlite connection read-only via URI, then wrap it.
    uri = f"sqlite:///file:{DB_PATH}?mode=ro&uri=true"
    return SQLDatabase.from_uri(uri)


def data_agent(state: AgentState) -> dict:
    db = _get_db()
    llm = get_llm()

    prompt = (
        f"You write SQLite SELECT queries only.\n"
        f"Schema:\n{db.get_table_info()}\n\n"
        f"Question: {state['question']}\n"
        f"Return ONE single SQLite SELECT query that answers it. "
        f"SQL only, no explanation, no markdown fences."
    )
    raw_sql = llm_text(llm.invoke(prompt))

    try:
        sql = _validate_select(raw_sql)
        result = db.run(sql)
        text = f"SQL: {sql}\n→ Result: {result}"
    except NotReadOnlyError as e:
        text = f"SQL generation rejected by read-only guard: {e}"
    except sqlite3.Error as e:
        text = f"SQL execution error: {e}"
    except Exception as e:
        text = f"Data agent error: {e}"

    return {
        "sql_result": text,
        "steps": state["steps"] + ["data(sql)"],
    }
