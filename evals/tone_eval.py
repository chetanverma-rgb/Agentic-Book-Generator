from __future__ import annotations

from app.models import Tone


TONE_MARKERS = {
    Tone.conversational: ["you", "plain", "small", "friend"],
    Tone.academic: ["evidence", "therefore", "analysis", "framework"],
    Tone.storyteller: ["scene", "character", "moment", "remember"],
    Tone.motivational: ["start", "choose", "momentum", "action"],
    Tone.witty: ["oddly", "annoyingly", "funny", "absurd"],
}


def score_tone(text: str, tone: Tone) -> dict:
    lowered = text.lower()
    markers = TONE_MARKERS[tone]
    hits = [marker for marker in markers if marker in lowered]
    return {"score": round(len(hits) / len(markers), 3), "markers": hits, "target": tone.value}

