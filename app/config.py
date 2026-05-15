from __future__ import annotations

from pathlib import Path
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT_DIR / "output"
PROMPT_DIR = ROOT_DIR / "prompts"
DOCS_DIR = ROOT_DIR / "docs"


class Settings(BaseSettings):
    """Runtime configuration.

    The system runs in deterministic offline mode when no configured provider
    key is present, which keeps tests and demos reproducible while preserving
    the production LLM code path for real deployments.
    """

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    llm_provider: str = "gemini"
    gemini_api_key: Optional[str] = None
    gemini_base_url: str = "https://generativelanguage.googleapis.com/v1beta"
    chat_model: str = "gemini-2.5-flash"
    embedding_provider: str = "local"
    embedding_model: str = "local-hash-embedding"
    llm_temperature: float = 0.4
    chroma_path: Path = OUTPUT_DIR / "chroma"
    trace_path: Path = OUTPUT_DIR / "traces"
    memory_path: Path = OUTPUT_DIR / "memory"
    book_path: Path = OUTPUT_DIR / "books"
    evaluation_path: Path = OUTPUT_DIR / "evaluations"
    max_agent_retries: int = 2
    offline_mode: bool = False

    @property
    def use_llm(self) -> bool:
        return bool(self.gemini_api_key) and not self.offline_mode

    @property
    def llm_api_key(self) -> Optional[str]:
        return self.gemini_api_key

    @property
    def llm_base_url(self) -> Optional[str]:
        return self.gemini_base_url

    @property
    def use_remote_embeddings(self) -> bool:
        return False


settings = Settings()

for directory in [
    OUTPUT_DIR,
    settings.trace_path,
    settings.memory_path,
    settings.book_path,
    settings.evaluation_path,
    settings.chroma_path,
]:
    directory.mkdir(parents=True, exist_ok=True)
