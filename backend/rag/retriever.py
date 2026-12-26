"""Lazy-loaded ChromaDB semantic retriever with local Hugging Face cache support."""

import logging
import sqlite3
from pathlib import Path

logger = logging.getLogger(__name__)

EMBEDDING_MODEL = "BAAI/bge-small-en-v1.5"
CHROMA_DB_PATH = Path(__file__).resolve().parent / "chroma_db"

_embedding_model = None
_vector_db = None


def _load_embeddings():
    global _embedding_model
    if _embedding_model is not None:
        return _embedding_model

    from langchain_huggingface import HuggingFaceEmbeddings

    # Prefer cached local weights to avoid unnecessary network stalls at startup.
    try:
        _embedding_model = HuggingFaceEmbeddings(
            model_name=EMBEDDING_MODEL,
            model_kwargs={"local_files_only": True},
        )
    except Exception:
        logger.info("HF embedding cache miss for %s; downloading model...", EMBEDDING_MODEL)
        _embedding_model = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)
    return _embedding_model


def get_vector_db():
    global _vector_db
    if _vector_db is not None:
        return _vector_db

    sqlite_file = CHROMA_DB_PATH / "chroma.sqlite3"
    if not sqlite_file.exists():
        logger.warning("ChromaDB not found at %s; RAG retrieval disabled.", CHROMA_DB_PATH)
        return None

    from langchain_chroma import Chroma

    embeddings = _load_embeddings()
    _vector_db = Chroma(
        persist_directory=str(CHROMA_DB_PATH),
        embedding_function=embeddings,
    )
    return _vector_db


def count_indexed_chunks() -> int:
    """Count persisted chunks directly from ChromaDB SQLite without loading HF weights."""
    sqlite_file = CHROMA_DB_PATH / "chroma.sqlite3"
    if not sqlite_file.exists():
        return 0
    with sqlite3.connect(str(sqlite_file)) as conn:
        row = conn.execute("SELECT COUNT(*) FROM embeddings").fetchone()
        return int(row[0]) if row else 0


def retrieve_documents(question: str, k: int = 5, threshold: float = 0.55):
    vector_db = get_vector_db()
    if vector_db is None or not question.strip():
        return []

    results = vector_db.similarity_search_with_relevance_scores(question, k=k)
    return [doc for doc, score in results if score >= threshold]
