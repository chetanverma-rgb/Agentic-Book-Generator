from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse

from app.config import settings
from app.models import BookBrief, InsertChapterRequest, RegenerateChapterRequest
from app.workflow import BookWorkflow, insert_chapter_and_repair, regenerate_chapter
from evals.runner import evaluate_run
from observability.trace_logger import TraceLogger

app = FastAPI(title="Agentic Book Generation System", version="1.0.0")


@app.get("/", response_class=HTMLResponse)
def ui() -> str:
    return """
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Agentic Book Generator</title>
  <style>
    :root {
      color-scheme: light;
      --ink: #1d2430;
      --muted: #607084;
      --line: #d7dee8;
      --panel: #ffffff;
      --band: #f3f6fa;
      --accent: #176b87;
      --accent-dark: #0f4d63;
      --ok: #176f42;
      --bad: #9d2a2a;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      color: var(--ink);
      background: var(--band);
    }
    header {
      padding: 28px 40px 20px;
      background: #fff;
      border-bottom: 1px solid var(--line);
    }
    h1 { margin: 0 0 8px; font-size: 28px; letter-spacing: 0; }
    header p { margin: 0; color: var(--muted); max-width: 860px; line-height: 1.5; }
    main {
      display: grid;
      grid-template-columns: minmax(320px, 520px) minmax(320px, 1fr);
      gap: 24px;
      padding: 24px 40px 40px;
    }
    section {
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 20px;
    }
    h2 { margin: 0 0 16px; font-size: 18px; }
    label { display: block; font-weight: 650; margin: 14px 0 6px; }
    input, select, textarea {
      width: 100%;
      border: 1px solid #bac6d4;
      border-radius: 6px;
      padding: 10px 11px;
      font: inherit;
      background: #fff;
      color: var(--ink);
    }
    textarea { min-height: 132px; resize: vertical; line-height: 1.45; }
    .row { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
    button {
      margin-top: 18px;
      width: 100%;
      border: 0;
      border-radius: 6px;
      padding: 12px 14px;
      font: inherit;
      font-weight: 750;
      color: #fff;
      background: var(--accent);
      cursor: pointer;
    }
    button:hover { background: var(--accent-dark); }
    button:disabled { cursor: wait; opacity: .68; }
    .status {
      margin-top: 14px;
      padding: 12px;
      border-radius: 6px;
      background: #eef6f2;
      color: var(--ok);
      border: 1px solid #c9e5d8;
      min-height: 44px;
    }
    .status.error {
      background: #fff1f1;
      color: var(--bad);
      border-color: #efcaca;
    }
    .links {
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 10px;
      margin: 16px 0;
    }
    .links a {
      display: block;
      text-align: center;
      color: var(--accent-dark);
      border: 1px solid var(--line);
      border-radius: 6px;
      padding: 10px;
      text-decoration: none;
      background: #f9fbfd;
      font-weight: 650;
    }
    pre {
      white-space: pre-wrap;
      word-break: break-word;
      background: #101820;
      color: #e7edf4;
      border-radius: 8px;
      padding: 16px;
      min-height: 300px;
      overflow: auto;
    }
    @media (max-width: 860px) {
      header { padding: 22px 18px 16px; }
      main { grid-template-columns: 1fr; padding: 18px; }
      .row, .links { grid-template-columns: 1fr; }
    }
  </style>
</head>
<body>
  <header>
    <h1>Agentic Book Generator</h1>
    <p>Create a structured book through the planner, researcher, writer, humanizer, editor, fact checker, memory keeper, and assembler pipeline.</p>
  </header>
  <main>
    <section>
      <h2>Book Brief</h2>
      <form id="bookForm">
        <label for="topic">Topic</label>
        <input id="topic" value="Personal Finance" required />

        <div class="row">
          <div>
            <label for="reader_profile">Reader Profile</label>
            <input id="reader_profile" value="Beginners" required />
          </div>
          <div>
            <label for="genre">Genre</label>
            <input id="genre" value="Non-fiction" required />
          </div>
        </div>

        <div class="row">
          <div>
            <label for="tone">Tone</label>
            <select id="tone">
              <option>Conversational</option>
              <option>Academic</option>
              <option>Storyteller</option>
              <option>Motivational</option>
              <option>Witty</option>
            </select>
          </div>
          <div>
            <label for="chapters">Chapters</label>
            <input id="chapters" type="number" value="10" min="1" max="60" required />
          </div>
        </div>

        <label for="words_per_chapter">Words Per Chapter</label>
        <input id="words_per_chapter" type="number" value="2500" min="300" max="10000" required />

        <label for="recurring_characters">Recurring Characters</label>
        <input id="recurring_characters" placeholder="Mira, Jonas" />

        <label for="additional_context">Context / Instructions</label>
        <textarea id="additional_context" placeholder="Audience details, must-cover ideas, constraints, examples, or source notes."></textarea>

        <button id="generateBtn" type="submit">Generate Book</button>
        <div id="status" class="status">Ready.</div>
      </form>
    </section>
    <section>
      <h2>Run Output</h2>
      <div id="links" class="links"></div>
      <pre id="result">{}</pre>
    </section>
  </main>
  <script>
    const form = document.getElementById("bookForm");
    const statusBox = document.getElementById("status");
    const resultBox = document.getElementById("result");
    const linksBox = document.getElementById("links");
    const button = document.getElementById("generateBtn");

    function setStatus(text, isError = false) {
      statusBox.textContent = text;
      statusBox.classList.toggle("error", isError);
    }

    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      button.disabled = true;
      linksBox.innerHTML = "";
      setStatus("Generating. This can take a while for long books.");
      const characters = document.getElementById("recurring_characters").value
        .split(",")
        .map(item => item.trim())
        .filter(Boolean);
      const payload = {
        topic: document.getElementById("topic").value,
        reader_profile: document.getElementById("reader_profile").value,
        tone: document.getElementById("tone").value,
        genre: document.getElementById("genre").value,
        chapters: Number(document.getElementById("chapters").value),
        words_per_chapter: Number(document.getElementById("words_per_chapter").value),
        recurring_characters: characters,
        additional_context: document.getElementById("additional_context").value
      };
      try {
        const response = await fetch("/generate-book", {
          method: "POST",
          headers: {"Content-Type": "application/json"},
          body: JSON.stringify(payload)
        });
        const data = await response.json();
        if (!response.ok) throw new Error(JSON.stringify(data));
        resultBox.textContent = JSON.stringify(data, null, 2);
        linksBox.innerHTML = `
          <a href="${data.downloads.docx}">DOCX</a>
          <a href="${data.downloads.pdf}">PDF</a>
          <a href="${data.downloads.manuscript}">Manuscript</a>
        `;
        setStatus(`Done. Run ID: ${data.run_id}`);
      } catch (error) {
        resultBox.textContent = String(error);
        setStatus("Generation failed. Check the response and server logs.", true);
      } finally {
        button.disabled = false;
      }
    });
  </script>
</body>
</html>
"""


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/generate-book")
def generate_book(brief: BookBrief) -> dict:
    state = BookWorkflow().generate(brief)
    artifacts = state.artifacts
    return {
        "run_id": state.run_id,
        "downloads": {
            "docx": f"/artifact/{state.run_id}/docx",
            "pdf": f"/artifact/{state.run_id}/pdf",
            "manuscript": f"/artifact/{state.run_id}/manuscript",
        },
        "trace_url": f"/trace/{state.run_id}",
        "evaluation_url": f"/evaluation/{state.run_id}",
        "docx_path": str(artifacts.docx_path) if artifacts else None,
        "pdf_path": str(artifacts.pdf_path) if artifacts else None,
        "docx_file": artifacts.docx_path.name if artifacts else None,
        "pdf_file": artifacts.pdf_path.name if artifacts else None,
        "manuscript_file": artifacts.manuscript_json_path.name if artifacts else None,
        "trace_path": str(artifacts.trace_path) if artifacts else None,
        "evaluation_path": str(artifacts.evaluation_path) if artifacts and artifacts.evaluation_path else None,
        "errors": state.errors,
    }


@app.post("/insert-chapter")
def insert_chapter(request: InsertChapterRequest) -> dict:
    try:
        return insert_chapter_and_repair(request)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/regenerate-chapter")
def regenerate(request: RegenerateChapterRequest) -> dict:
    try:
        return regenerate_chapter(request)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/trace/{run_id}")
def get_trace(run_id: str) -> list[dict]:
    return TraceLogger(run_id).read_all()


@app.get("/evaluation/{run_id}")
def get_evaluation(run_id: str) -> dict:
    try:
        return evaluate_run(run_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=f"No evaluation source found for {run_id}") from exc


@app.get("/artifact/{run_id}/{kind}")
def get_artifact(run_id: str, kind: str) -> FileResponse:
    run_dir = settings.book_path / run_id
    docx_files = sorted(run_dir.glob("*.docx"))
    pdf_files = sorted(run_dir.glob("*.pdf"))
    manuscript_files = sorted(path for path in run_dir.glob("*manuscript.json"))
    allowed = {
        "docx": docx_files[0] if docx_files else run_dir / f"{run_id}.docx",
        "pdf": pdf_files[0] if pdf_files else run_dir / f"{run_id}.pdf",
        "manuscript": manuscript_files[0] if manuscript_files else run_dir / "manuscript.json",
    }
    if kind not in allowed:
        raise HTTPException(status_code=404, detail="Unknown artifact kind")
    path = allowed[kind]
    resolved = path.resolve()
    if not str(resolved).startswith(str(settings.book_path.resolve())) or not resolved.exists():
        raise HTTPException(status_code=404, detail="Artifact not found")
    media_types = {
        "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "pdf": "application/pdf",
        "manuscript": "application/json",
    }
    return FileResponse(resolved, media_type=media_types[kind], filename=resolved.name)
