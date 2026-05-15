from __future__ import annotations


def estimate_tokens(text: str) -> int:
    """Small deterministic approximation used for offline trace accounting."""

    if not text:
        return 0
    return max(1, int(len(text.split()) * 1.33))

