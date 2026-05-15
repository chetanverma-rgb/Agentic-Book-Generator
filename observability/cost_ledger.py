from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CostRate:
    input_per_million: float
    output_per_million: float


RATES = {
    "gemini-1.5-pro": CostRate(input_per_million=0.0, output_per_million=0.0),
    "gemini-1.5-flash": CostRate(input_per_million=0.0, output_per_million=0.0),
    "gemini-2.0-flash": CostRate(input_per_million=0.0, output_per_million=0.0),
    "gemini-2.5-flash": CostRate(input_per_million=0.0, output_per_million=0.0),
    "offline": CostRate(input_per_million=0.0, output_per_million=0.0),
}


def estimate_cost(model: str, input_tokens: int, output_tokens: int) -> float:
    rate = RATES.get(model, RATES["offline"])
    return (input_tokens / 1_000_000) * rate.input_per_million + (output_tokens / 1_000_000) * rate.output_per_million
