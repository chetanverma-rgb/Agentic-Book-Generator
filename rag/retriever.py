from __future__ import annotations

from observability.trace_logger import TraceLogger
from rag.vector_store import VectorStore


class Retriever:
    def __init__(self, trace: TraceLogger):
        self.trace = trace
        self.store = VectorStore()

    def retrieve(self, query: str, top_k: int = 5) -> list[dict]:
        results = self.store.query(query, top_k=top_k)
        self.trace.event("researcher", "rag_retrieval", {"query": query, "top_k": top_k, "results": results})
        return results

