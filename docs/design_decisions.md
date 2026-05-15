# Design Decision Log

1. Use LangGraph for explicit DAG orchestration.
2. Use Pydantic for all inter-agent contracts.
3. Keep document assembly deterministic rather than LLM-generated.
4. Support offline fallbacks so the demo can run without secrets.
5. Apply a dedicated Humanizer Agent because prose quality is a primary assessment criterion.
6. Use citation-or-soften policy to avoid fabricated references.
7. Rebuild outputs after repair rather than patching binary documents in place.

