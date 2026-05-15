from __future__ import annotations

import json
from typing import Any, Type, TypeVar
import httpx
from pydantic import BaseModel
from tenacity import retry, stop_after_attempt, wait_exponential

from app.config import PROMPT_DIR, settings
from observability.cost_ledger import estimate_cost
from observability.token_tracker import estimate_tokens
from observability.trace_logger import TraceLogger

T = TypeVar("T", bound=BaseModel)


class AgentError(RuntimeError):
    pass


class BaseAgent:
    name: str = "base"
    prompt_file: str = ""

    def __init__(self, trace: TraceLogger):
        self.trace = trace

    def prompt_template(self) -> str:
        if not self.prompt_file:
            return ""
        path = PROMPT_DIR / self.prompt_file
        return path.read_text(encoding="utf-8")

    def render_prompt(self, **kwargs: Any) -> str:
        payload = json.dumps(kwargs, default=str, ensure_ascii=False, indent=2)
        return f"{self.prompt_template()}\n\nINPUT JSON:\n{payload}"

    @retry(wait=wait_exponential(multiplier=1, min=1, max=8), stop=stop_after_attempt(settings.max_agent_retries))
    def structured_llm(self, prompt: str, schema: Type[T]) -> T:
        if not settings.use_llm:
            raise AgentError("LLM disabled; use offline implementation.")
        schema_prompt = (
            f"{prompt}\n\nReturn only JSON that validates this schema:\n"
            f"{json.dumps(schema.model_json_schema(), ensure_ascii=False)}"
        )
        response = self._chat_completion(schema_prompt)
        result = schema.model_validate_json(response)
        input_tokens = estimate_tokens(prompt)
        output_tokens = estimate_tokens(response)
        self.trace.event(
            self.name,
            "llm_call",
            {"schema": schema.__name__, "provider": settings.llm_provider, "model": settings.chat_model},
            prompt=prompt,
            response=response,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cost=estimate_cost(settings.chat_model, input_tokens, output_tokens),
        )
        return result

    def _chat_completion(self, prompt: str) -> str:
        endpoint = f"{settings.llm_base_url.rstrip('/')}/models/{settings.chat_model}:generateContent"
        payload = {
            "systemInstruction": {
                "parts": [{"text": "You are a structured-output agent. Return valid JSON only."}]
            },
            "contents": [
                {
                    "role": "user",
                    "parts": [{"text": prompt}],
                }
            ],
            "generationConfig": {
                "temperature": settings.llm_temperature,
                "responseMimeType": "application/json",
            },
        }
        headers = {"Content-Type": "application/json", "x-goog-api-key": settings.llm_api_key}
        with httpx.Client(timeout=120) as client:
            response = client.post(endpoint, headers=headers, json=payload)
            response.raise_for_status()
            data = response.json()
        parts = data["candidates"][0]["content"]["parts"]
        text = "".join(part.get("text", "") for part in parts).strip()
        if text.startswith("```json"):
            text = text.removeprefix("```json").removesuffix("```").strip()
        elif text.startswith("```"):
            text = text.removeprefix("```").removesuffix("```").strip()
        return text

    def log_output(self, event_type: str, payload: Any) -> None:
        if isinstance(payload, BaseModel):
            body = payload.model_dump()
        else:
            body = payload
        self.trace.event(self.name, event_type, body)
