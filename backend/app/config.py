"""
F1 — Config: loads keys from .env, exposes shared LLM / embeddings singletons.
Nothing here should ever be committed with real keys — see .env.example.
"""
import os
from functools import lru_cache
from dotenv import load_dotenv

load_dotenv()



class Settings:
    google_api_key: str = os.getenv("GOOGLE_API_KEY", "")
    tavily_api_key: str = os.getenv("TAVILY_API_KEY", "")
    deepseek_api_key: str = os.getenv("DEEPSEEK_API_KEY", "")

    langfuse_public_key: str = os.getenv("LANGFUSE_PUBLIC_KEY", "")
    langfuse_secret_key: str = os.getenv("LANGFUSE_SECRET_KEY", "")
    langfuse_host: str = os.getenv("LANGFUSE_HOST", "https://cloud.langfuse.com")

    qdrant_url: str = os.getenv("QDRANT_URL", "")
    qdrant_api_key: str = os.getenv("QDRANT_API_KEY", "")
    vector_collection: str = os.getenv("VECTOR_COLLECTION", "analyst_docs")
    memory_collection: str = os.getenv("MEMORY_COLLECTION", "analyst_memory")

    sql_db_path: str = os.getenv("SQL_DB_PATH", "data/company.db")

    chat_model: str = os.getenv("GEMINI_CHAT_MODEL", "gemini-3.1-flash-lite")

    max_revisions: int = int(os.getenv("MAX_REVISIONS", "2"))
    max_supervisor_steps: int = int(os.getenv("MAX_SUPERVISOR_STEPS", "8"))

    @property
    def has_google_key(self) -> bool:
        return bool(self.google_api_key)

    @property
    def has_tavily_key(self) -> bool:
        return bool(self.tavily_api_key)

    @property
    def has_langfuse_keys(self) -> bool:
        return bool(self.langfuse_public_key and self.langfuse_secret_key)


settings = Settings()


@lru_cache
def get_llm(temperature: float = 0.0):
    """Shared chat LLM. Gemini by default (free tier, no card)."""
    from langchain_google_genai import ChatGoogleGenerativeAI

    if not settings.has_google_key:
        raise RuntimeError(
            "GOOGLE_API_KEY is not set. Get a free key at "
            "https://aistudio.google.com/apikey and put it in backend/.env"
        )
    return ChatGoogleGenerativeAI(
        model=settings.chat_model,
        temperature=temperature,
        google_api_key=settings.google_api_key,
    )


@lru_cache
def get_embeddings():
    """Shared embeddings client. Gemini embeddings — same key as the LLM."""
    from langchain_google_genai import GoogleGenerativeAIEmbeddings

    if not settings.has_google_key:
        raise RuntimeError(
            "GOOGLE_API_KEY is not set. Get a free key at "
            "https://aistudio.google.com/apikey and put it in backend/.env"
        )
    return GoogleGenerativeAIEmbeddings(
        model="models/gemini-embedding-001",
        google_api_key=settings.google_api_key,
        output_dimensionality=768,
    )


def llm_text(response) -> str:
    """
    Safely extract plain text from an LLM response. Newer Gemini models
    return `.content` as a list of blocks (e.g. extended-thinking output
    with a {"type": "text", "text": ..., "extras": {"signature": ...}}
    shape) instead of a plain string — this normalizes either case.
    """
    content = response.content
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, dict):
                if block.get("type") == "text":
                    parts.append(block.get("text", ""))
            elif isinstance(block, str):
                parts.append(block)
        return "".join(parts)
    return str(content)
