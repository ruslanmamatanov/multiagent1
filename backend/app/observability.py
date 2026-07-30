"""
F12 — Observability. Traces every agent step, tool call, token and cost to
Langfuse. Returns an empty callback list gracefully if keys aren't set, so
the rest of the project works with $0 spend and no signup required.
"""
from app.config import settings


def get_callbacks() -> list:
    if not settings.has_langfuse_keys:
        return []
    try:
        from langfuse.callback import CallbackHandler
    except ImportError:
        return []

    handler = CallbackHandler(
        public_key=settings.langfuse_public_key,
        secret_key=settings.langfuse_secret_key,
        host=settings.langfuse_host,
    )
    return [handler]


def traced_ask(question: str, recursion_limit: int = 25):
    """Same as graph.ask(), but attaches Langfuse tracing when configured."""
    from app.graph import get_app
    from app.state import new_state
    from app.memory import remember

    app = get_app()
    callbacks = get_callbacks()
    final_state = app.invoke(
        new_state(question),
        config={"recursion_limit": recursion_limit, "callbacks": callbacks},
    )
    remember(question, final_state["answer"])
    return final_state
