# Architecture

The system is a LangGraph DAG:

`Planner -> Chapter Worker Loop -> Assembler -> Evaluator`

The chapter worker loop executes:

`Research -> Writer -> Humanizer -> Editor -> Fact Checker -> Memory Keeper`

State is passed as Pydantic models. Persistent memory is stored as JSON in `output/memory/{run_id}.json`; traces are JSONL in `output/traces/{run_id}.jsonl`; generated books are stored in `output/books/{run_id}/`.

The implementation supports Google Gemini chat calls by default when `LLM_PROVIDER=gemini` and `GEMINI_API_KEY` are present. Deterministic offline fallbacks keep the MVP runnable during assessment while preserving production integration points.

RAG embeddings use local deterministic hash embeddings by default.

Repair pipeline:

When a chapter is inserted, the system updates the plan, increments downstream chapter numbers, repairs chapter-indexed memory, regenerates affected manuscript state, rebuilds DOCX/PDF, repairs the TOC and glossary through deterministic reassembly, and writes a new evaluation report.
