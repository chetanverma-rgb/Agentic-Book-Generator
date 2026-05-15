from __future__ import annotations


def score_callbacks(manuscript: dict) -> dict:
    callbacks = manuscript.get("memory", {}).get("callbacks", [])
    chapters = manuscript.get("chapters", [])
    used = sum(len(chapter.get("callbacks_used", [])) for chapter in chapters)
    open_callbacks = [item for item in callbacks if item.get("status") == "open"]
    score = 1.0 if callbacks and used else 0.4 if callbacks else 0.2
    return {"score": score, "callbacks_indexed": len(callbacks), "callbacks_used": used, "open_callbacks": len(open_callbacks)}

