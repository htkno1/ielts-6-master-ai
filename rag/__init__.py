"""Local, dependency-light retrieval utilities for IELTS study material."""

from .chunking import chunk_document
from .embeddings import cosine_similarity, embed, tokenize
from .seed import master_method_documents, seed_documents, strategy_documents
from .vector_store import build_context, format_sources, search_chunks

__all__ = [
    "chunk_document",
    "embed",
    "tokenize",
    "cosine_similarity",
    "search_chunks",
    "build_context",
    "format_sources",
    "seed_documents",
    "strategy_documents",
    "master_method_documents",
]
