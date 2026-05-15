# Multi-Agent AI Book Generation System

Production-style assessment implementation for generating publication-ready books from a structured brief.

## What It Implements

- FastAPI backend
- LangGraph orchestration
- Required agents: Planner, Researcher, Writer, Humanizer, Editor, Fact Checker, Memory Keeper, Assembler
- Pydantic structured outputs for inter-agent contracts
- Persistent JSON memory with facts, concepts, callbacks, tone profile, and decision log
- RAG retrieval over a curated cited corpus with embedding facade
- JSONL observability traces
- Token/cost estimation
- Rule-based evaluation reports
- DOCX and PDF generation with front matter, body chapters, back matter, TOC entries, page numbering, and references
- Chapter insertion repair pipeline

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Optional real LLM mode with Google Gemini:

```bash
copy .env.example .env
```

Then edit `.env`:

```env
LLM_PROVIDER=gemini
GEMINI_API_KEY=your_google_gemini_api_key_here
GEMINI_BASE_URL=https://generativelanguage.googleapis.com/v1beta
CHAT_MODEL=gemini-2.5-flash
EMBEDDING_PROVIDER=local
OFFLINE_MODE=false
```

Gemini chat uses a direct HTTP call to the Google Generative Language `generateContent` endpoint.

RAG embeddings default to `local`, using deterministic hash embeddings for the curated source corpus.

Without a configured provider key, the project runs in deterministic offline mode for demo and tests.

## Run

Generate Test A:

```bash
python main.py demo
```

Run full demo suite:

```bash
python main.py demo-suite
```

Serve API:

```bash
python main.py serve --port 8000
```

## API

`POST /generate-book`

```json
{
  "topic": "Personal Finance",
  "reader_profile": "Beginners",
  "tone": "Conversational",
  "genre": "Non-fiction",
  "chapters": 10,
  "words_per_chapter": 2500,
  "recurring_characters": [],
  "additional_context": "Use examples relevant to salaried young adults and avoid jargon."
}
```

`POST /insert-chapter`

```json
{
  "run_id": "existing-run-id",
  "after_chapter": 4,
  "title": "When Life Interrupts the Plan",
  "summary": "A bridge chapter about adapting budgets and goals when reality changes."
}
```

`GET /trace/{run_id}`

`GET /evaluation/{run_id}`

## Output

Artifacts are written under:

- `output/books/{run_id}/{run_id}.docx`
- `output/books/{run_id}/{run_id}.pdf`
- `output/books/{run_id}/manuscript.json`
- `output/traces/{run_id}.jsonl`
- `output/memory/{run_id}.json`
- `output/evaluations/{run_id}.json`

## Documentation

- `docs/architecture.md`
- `docs/memory_schema.md`
- `docs/prompt_dossier.md`
- `docs/design_decisions.md`
- `docs/evaluation_report_template.md`
