from __future__ import annotations

from typing import Iterable, List


def chunk_text(text: str, chunk_size: int = 900, overlap: int = 120) -> List[str]:
    words = text.split()
    if not words:
        return []
    chunks = []
    start = 0
    while start < len(words):
        end = min(start + chunk_size, len(words))
        chunks.append(" ".join(words[start:end]))
        if end == len(words):
            break
        start = max(0, end - overlap)
    return chunks


def chunk_documents(docs: Iterable[dict]) -> list[dict]:
    records: list[dict] = []
    for doc in docs:
        for idx, chunk in enumerate(chunk_text(doc["text"])):
            item = dict(doc)
            item["text"] = chunk
            item["chunk_index"] = idx
            item["source_id"] = f"{doc['source_id']}-{idx}"
            records.append(item)
    return records

