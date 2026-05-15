from __future__ import annotations


def score_factuality(manuscript: dict) -> dict:
    chapters = manuscript.get("chapters", [])
    citation_count = sum(len(chapter.get("citations", [])) for chapter in chapters)
    refs = dict(manuscript.get("back_matter", [])).get("References", "")
    fabricated = citation_count > 0 and not refs.strip()
    score = 0.0 if fabricated else min(1.0, citation_count / max(1, len(chapters)))
    return {"score": round(score, 3), "citation_count": citation_count, "fabricated_reference_risk": fabricated}

