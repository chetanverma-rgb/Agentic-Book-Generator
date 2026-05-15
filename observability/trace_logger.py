from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from app.config import settings


class TraceLogger:
    """Append-only JSONL trace logger for every run."""

    def __init__(self, run_id: str):
        self.run_id = run_id
        self.path = settings.trace_path / f"{run_id}.jsonl"
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def event(
        self,
        agent: str,
        event_type: str,
        payload: Dict[str, Any],
        prompt: Optional[str] = None,
        response: Optional[str] = None,
        input_tokens: int = 0,
        output_tokens: int = 0,
        cost: float = 0.0,
    ) -> None:
        record = {
            "run_id": self.run_id,
            "agent": agent,
            "event_type": event_type,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "cost": round(cost, 6),
            "prompt": prompt,
            "response": response,
            "payload": payload,
        }
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, default=str, ensure_ascii=False) + "\n")

    def read_all(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        return [json.loads(line) for line in self.path.read_text(encoding="utf-8").splitlines() if line.strip()]

