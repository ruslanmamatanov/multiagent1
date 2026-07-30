"""
F2 — Ingestion & vector store.
Loads documents from data/docs, chunks them, embeds with Gemini, stores in Qdrant.
Qdrant runs "embedded" (local, on-disk, no signup) unless QDRANT_URL is set in .env,
in which case it uses Qdrant Cloud.
"""
from pathlib import Path
from functools import lru_cache

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from langchain_qdrant import QdrantVectorStore
from qdrant_client import QdrantClient
from qdrant_client.http.models import Distance, VectorParams

from app.config import settings, get_embeddings

DOCS_DIR = Path(__file__).resolve().parent.parent / "data" / "docs"
LOCAL_QDRANT_PATH = str(Path(__file__).resolve().parent.parent / "data" / "qdrant_local")

EMBEDDING_DIM = 768  # text-embedding-004 output size


@lru_cache
def _make_client() -> QdrantClient:
    if settings.qdrant_url:
        return QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key or None)
    # embedded / local mode — no signup, persists to disk.
    # Cached so the vectorstore and memory store share ONE client — the
    # embedded Qdrant backend only allows a single process handle per folder.
    return QdrantClient(path=LOCAL_QDRANT_PATH)


def _ensure_collection(client: QdrantClient, name: str):
    existing = [c.name for c in client.get_collections().collections]
    if name not in existing:
        client.create_collection(
            collection_name=name,
            vectors_config=VectorParams(size=EMBEDDING_DIM, distance=Distance.COSINE),
        )


@lru_cache
def get_vectorstore() -> QdrantVectorStore:
    client = _make_client()
    _ensure_collection(client, settings.vector_collection)
    return QdrantVectorStore(
        client=client,
        collection_name=settings.vector_collection,
        embedding=get_embeddings(),
    )


@lru_cache
def get_memory_store() -> QdrantVectorStore:
    """Separate collection used by F10 long-term memory (past turns)."""
    client = _make_client()
    _ensure_collection(client, settings.memory_collection)
    return QdrantVectorStore(
        client=client,
        collection_name=settings.memory_collection,
        embedding=get_embeddings(),
    )


def load_documents(docs_dir: Path = DOCS_DIR) -> list[Document]:
    docs = []
    for path in sorted(docs_dir.glob("**/*")):
        if path.suffix.lower() in {".md", ".txt"}:
            docs.append(Document(page_content=path.read_text(), metadata={"source": path.name}))
        elif path.suffix.lower() == ".pdf":
            from langchain_community.document_loaders import PyPDFLoader
            docs.extend(PyPDFLoader(str(path)).load())
    return docs


def ingest(docs_dir: Path = DOCS_DIR) -> int:
    """Chunk + embed + upsert. Returns number of chunks written."""
    docs = load_documents(docs_dir)
    if not docs:
        raise RuntimeError(f"No .md/.txt/.pdf files found in {docs_dir}")

    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=150)
    chunks = splitter.split_documents(docs)

    vs = get_vectorstore()
    vs.add_documents(chunks)
    return len(chunks)


if __name__ == "__main__":
    n = ingest()
    print(f"Ingested {n} chunks into collection '{settings.vector_collection}'")

    # smoke test
    vs = get_vectorstore()
    hits = vs.similarity_search("Why is churn high in APAC?", k=3)
    print(f"\nSimilarity search smoke test — {len(hits)} hits:")
    for h in hits:
        print(" -", h.metadata.get("source"), "::", h.page_content[:80].replace("\n", " "), "...")
