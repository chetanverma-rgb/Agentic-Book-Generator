from __future__ import annotations

import json
from datetime import datetime, timezone

from langgraph.graph import END, StateGraph

from agents.assembler import AssemblerAgent
from agents.editor import EditorAgent
from agents.fact_checker import FactCheckerAgent
from agents.humanizer import HumanizerAgent
from agents.memory_keeper import MemoryKeeperAgent
from agents.planner import PlannerAgent
from agents.researcher import ResearchAgent
from agents.writer import WriterAgent
from app.config import settings
from app.models import BookBrief, BookPlan, ChapterPlan, InsertChapterRequest, RegenerateChapterRequest, WorkflowState
from evals.runner import evaluate_run
from memory.registry import MemoryRegistry
from observability.trace_logger import TraceLogger


class BookWorkflow:
    """LangGraph orchestration for the multi-agent pipeline.

    The graph keeps orchestration explicit while chapter production uses an
    orchestrator-worker loop inside the writer node so each chapter receives the
    same recoverable sequence: research -> write -> humanize -> edit -> fact
    check -> memory absorb.
    """

    def __init__(self):
        graph = StateGraph(WorkflowState)
        graph.add_node("planning_stage", self._plan)
        graph.add_node("chapter_worker_stage", self._produce_chapters)
        graph.add_node("assembly_stage", self._assemble)
        graph.add_node("evaluation_stage", self._evaluate)
        graph.set_entry_point("planning_stage")
        graph.add_edge("planning_stage", "chapter_worker_stage")
        graph.add_edge("chapter_worker_stage", "assembly_stage")
        graph.add_edge("assembly_stage", "evaluation_stage")
        graph.add_edge("evaluation_stage", END)
        self.graph = graph.compile()

    def generate(self, brief: BookBrief) -> WorkflowState:
        state = WorkflowState(brief=brief)
        result = self.graph.invoke(state)
        return result if isinstance(result, WorkflowState) else WorkflowState.model_validate(result)

    def _plan(self, state: WorkflowState) -> WorkflowState:
        trace = TraceLogger(state.run_id)
        memory = MemoryRegistry(state.run_id, trace)
        state.plan = PlannerAgent(trace).run(state.brief, memory)
        return state

    def _produce_chapters(self, state: WorkflowState) -> WorkflowState:
        assert state.plan is not None
        trace = TraceLogger(state.run_id)
        memory = MemoryRegistry(state.run_id, trace)
        researcher = ResearchAgent(trace)
        writer = WriterAgent(trace)
        humanizer = HumanizerAgent(trace)
        editor = EditorAgent(trace)
        fact_checker = FactCheckerAgent(trace)
        memory_keeper = MemoryKeeperAgent(trace)

        for chapter in state.plan.chapters:
            try:
                research = researcher.run(state.brief, chapter, memory)
                draft = writer.run(state.brief, chapter, research, memory)
                humanized = humanizer.run(state.brief, draft, memory)
                edited = editor.run(state.brief, humanized, memory)
                checked, report = fact_checker.run(edited, memory)
                memory_keeper.absorb_chapter(checked, memory)
                state.research[chapter.chapter_number] = research
                state.drafts[chapter.chapter_number] = draft
                state.humanized[chapter.chapter_number] = humanized
                state.edited[chapter.chapter_number] = checked
                state.fact_checks[chapter.chapter_number] = report
            except Exception as exc:  # recoverable failure path is traced and then raised after context is stored
                message = f"chapter {chapter.chapter_number} failed: {exc}"
                state.errors.append(message)
                trace.event("orchestrator", "recoverable_failure", {"error": message})
                raise
        return state

    def _assemble(self, state: WorkflowState) -> WorkflowState:
        assert state.plan is not None
        trace = TraceLogger(state.run_id)
        memory = MemoryRegistry(state.run_id, trace)
        chapters = [state.edited[number] for number in sorted(state.edited)]
        state.artifacts = AssemblerAgent(trace).run(state.brief, state.plan, chapters, memory)
        return state

    def _evaluate(self, state: WorkflowState) -> WorkflowState:
        trace = TraceLogger(state.run_id)
        report = evaluate_run(state.run_id)
        if state.artifacts:
            state.artifacts.evaluation_path = settings.evaluation_path / f"{state.run_id}.json"
        state.completed_at = datetime.now(timezone.utc)
        trace.event("evaluator", "evaluation_completed", report)
        return state


def insert_chapter_and_repair(request: InsertChapterRequest) -> dict:
    """Insert a planned chapter and repair numbering, memory, TOC, glossary, and outputs."""

    run_dir = settings.book_path / request.run_id
    manuscript_path = run_dir / "manuscript.json"
    if not manuscript_path.exists():
        raise FileNotFoundError(f"No manuscript found for run_id={request.run_id}")
    manuscript = json.loads(manuscript_path.read_text(encoding="utf-8"))
    trace = TraceLogger(request.run_id)
    memory = MemoryRegistry(request.run_id, trace)

    brief = BookBrief.model_validate(manuscript["brief"])
    plan = BookPlan.model_validate(manuscript["plan"])
    insert_at = request.after_chapter + 1
    new_plan = ChapterPlan(
        chapter_number=insert_at,
        title=request.title,
        summary=request.summary,
        key_concepts=["inserted continuity", brief.topic],
        callback_targets=[f"Bridge chapter {request.after_chapter} to chapter {insert_at + 1}"],
    )
    repaired_plans = []
    inserted = False
    for chapter in plan.chapters:
        if chapter.chapter_number == insert_at and not inserted:
            repaired_plans.append(new_plan)
            inserted = True
        if chapter.chapter_number >= insert_at:
            chapter = chapter.model_copy(update={"chapter_number": chapter.chapter_number + 1})
        repaired_plans.append(chapter)
    if not inserted:
        repaired_plans.append(new_plan)
    plan = plan.model_copy(update={"chapters": repaired_plans})
    brief = brief.model_copy(update={"chapters": len(repaired_plans)})
    memory.repair_after_insert(request.after_chapter)

    workflow_state = WorkflowState(run_id=request.run_id, brief=brief, plan=plan)
    trace.event("orchestrator", "repair_started", {"insert_after": request.after_chapter, "title": request.title})
    workflow = BookWorkflow()
    workflow_state = workflow._produce_chapters(workflow_state)
    workflow_state = workflow._assemble(workflow_state)
    workflow_state = workflow._evaluate(workflow_state)
    trace.event("orchestrator", "repair_completed", {"run_id": request.run_id})
    return {
        "run_id": request.run_id,
        "chapters": brief.chapters,
        "docx_path": str(workflow_state.artifacts.docx_path) if workflow_state.artifacts else None,
        "pdf_path": str(workflow_state.artifacts.pdf_path) if workflow_state.artifacts else None,
    }


def regenerate_chapter(request: RegenerateChapterRequest) -> dict:
    manuscript_path = settings.book_path / request.run_id / "manuscript.json"
    manuscript = json.loads(manuscript_path.read_text(encoding="utf-8"))
    brief = BookBrief.model_validate(manuscript["brief"]).model_copy(update={"tone": request.tone})
    plan = BookPlan.model_validate(manuscript["plan"])
    chapter = next(item for item in plan.chapters if item.chapter_number == request.chapter_number)
    trace = TraceLogger(request.run_id)
    memory = MemoryRegistry(request.run_id, trace)
    planner = PlannerAgent(trace)
    memory.set_tone(planner._tone_profile(brief))
    research = ResearchAgent(trace).run(brief, chapter, memory)
    draft = WriterAgent(trace).run(brief, chapter, research, memory)
    humanized = HumanizerAgent(trace).run(brief, draft, memory)
    edited = EditorAgent(trace).run(brief, humanized, memory)
    checked, report = FactCheckerAgent(trace).run(edited, memory)
    trace.event("orchestrator", "chapter_regenerated", {"chapter_number": request.chapter_number, "tone": request.tone.value})
    return {"chapter": checked.model_dump(), "fact_check": report.model_dump()}
