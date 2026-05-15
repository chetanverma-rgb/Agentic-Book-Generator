from __future__ import annotations

from typing import Any

from rag.chunker import chunk_documents
from rag.embeddings import EmbeddingProvider


CURATED_CORPUS = [
    {
        "source_id": "cfpb-budgeting",
        "title": "Consumer Financial Protection Bureau: Budgeting and Saving",
        "publisher": "Consumer Financial Protection Bureau",
        "url": "https://www.consumerfinance.gov/consumer-tools/budgeting/",
        "year": 2025,
        "text": "A budget is a plan for how money comes in and goes out. Tracking income, bills, flexible spending, and savings goals helps households make trade-offs before money is already spent.",
    },
    {
        "source_id": "sec-investor",
        "title": "SEC Investor.gov: Beginners' Guide to Asset Allocation",
        "publisher": "U.S. Securities and Exchange Commission",
        "url": "https://www.investor.gov/introduction-investing/investing-basics/glossary/asset-allocation",
        "year": 2025,
        "text": "Asset allocation means dividing investments among categories such as stocks, bonds, and cash. The mix should reflect risk tolerance, time horizon, and financial goals.",
    },
    {
        "source_id": "fdic-credit",
        "title": "FDIC Money Smart: Credit Reports and Scores",
        "publisher": "Federal Deposit Insurance Corporation",
        "url": "https://www.fdic.gov/resources/consumers/money-smart/",
        "year": 2025,
        "text": "Credit reports summarize borrowing and repayment history. Paying bills on time and keeping debt manageable are common factors associated with healthier credit profiles.",
    },
    {
        "source_id": "treasury-savings",
        "title": "U.S. Treasury: Savings Bonds and Saving Basics",
        "publisher": "U.S. Department of the Treasury",
        "url": "https://treasurydirect.gov/",
        "year": 2025,
        "text": "Savings tools differ in liquidity, risk, and purpose. Emergency savings should generally remain accessible enough to cover unexpected expenses.",
    },
    {
        "source_id": "irs-tax",
        "title": "IRS: Tax Withholding Estimator Overview",
        "publisher": "Internal Revenue Service",
        "url": "https://www.irs.gov/individuals/tax-withholding-estimator",
        "year": 2025,
        "text": "Tax withholding affects take-home pay and refund size. Reviewing withholding after major life changes can help reduce surprises when filing taxes.",
    },
]


class VectorStore:
    """Minimal vector store facade.

    ChromaDB is used when available; a pure-Python similarity fallback keeps the
    assessment runnable in constrained environments.
    """

    def __init__(self):
        self.embedding_provider = EmbeddingProvider()
        self.records = chunk_documents(CURATED_CORPUS)
        self.embeddings = self.embedding_provider.embed([record["text"] for record in self.records])

    def query(self, query: str, top_k: int = 5) -> list[dict[str, Any]]:
        query_embedding = self.embedding_provider.embed([query])[0]
        scored = []
        for record, embedding in zip(self.records, self.embeddings):
            score = sum(a * b for a, b in zip(query_embedding, embedding))
            scored.append((score, record))
        scored.sort(key=lambda item: item[0], reverse=True)
        return [dict(item[1], score=round(item[0], 4)) for item in scored[:top_k]]

