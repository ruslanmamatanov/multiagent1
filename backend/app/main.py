"""
Backend API. Exposes /ask (blocking) and /ask/stream (SSE — streams each
graph step live so the frontend can show the agent trace as it happens, per
F13). Also /ingest to (re)build the vector store and /health for a quick check.
"""
import json
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse

from app.config import settings
from app.state import new_state
from app.graph import get_app
from app.memory import remember
from app.observability import get_callbacks
from app.ingestion import ingest

app = FastAPI(title="Multi-Agent AI Analyst")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten to your Vercel domain before going to prod
    allow_methods=["*"],
    allow_headers=["*"],
)


class AskRequest(BaseModel):
    question: str


@app.get("/health")
def health():
    return {
        "status": "ok",
        "google_key_set": settings.has_google_key,
        "tavily_key_set": settings.has_tavily_key,
        "langfuse_keys_set": settings.has_langfuse_keys,
    }


@app.post("/ingest")
def ingest_docs():
    n = ingest()
    return {"chunks_ingested": n}


@app.post("/ask")
def ask(req: AskRequest):
    graph = get_app()
    final = graph.invoke(
        new_state(req.question),
        config={"recursion_limit": 40, "callbacks": get_callbacks()},
    )
    remember(req.question, final["answer"])
    return {
        "answer": final["answer"],
        "steps": final["steps"],
        "sql_result": final.get("sql_result"),
        "code_result": final.get("code_result"),
        "documents": final.get("documents", []),
    }


@app.get("/ask/stream")
async def ask_stream(question: str):
    """
    SSE stream of every graph step as it completes, so the frontend can show
    the live multi-agent trace (supervisor -> data -> code -> critic -> answer).
    """
    graph = get_app()

    async def event_gen():
        state = new_state(question)
        config = {"recursion_limit": 40, "callbacks": get_callbacks()}
        final_state = None
        async for chunk in graph.astream(state, config=config, stream_mode="values"):
            final_state = chunk
            steps = chunk.get("steps", [])
            last_step = steps[-1] if steps else None
            yield {
                "event": "step",
                "data": json.dumps({"last_step": last_step, "steps": steps}),
            }
        if final_state:
            remember(question, final_state.get("answer", ""))
            yield {
                "event": "final",
                "data": json.dumps(
                    {
                        "answer": final_state.get("answer", ""),
                        "steps": final_state.get("steps", []),
                        "sql_result": final_state.get("sql_result"),
                        "code_result": final_state.get("code_result"),
                    }
                ),
            }

    return EventSourceResponse(event_gen())
