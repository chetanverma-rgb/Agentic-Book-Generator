from __future__ import annotations

AI_TELLS = [
    "it's important to note",
    "delve into",
    "in today's fast-paced world",
    "landscape of",
    "unlock the power",
    "game-changer",
]


def score_ai_tells(text: str) -> dict:
    lowered = text.lower()
    hits = [phrase for phrase in AI_TELLS if phrase in lowered]
    score = max(0.0, 1.0 - (len(hits) * 0.15))
    return {"score": round(score, 3), "hits": hits}

