from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer

from agents.base import BaseAgent
from app.config import settings
from app.models import BookArtifacts, BookBrief, BookPlan, ChapterDraft, Source
from memory.registry import MemoryRegistry


def roman(number: int) -> str:
    pairs = [(1000, "m"), (900, "cm"), (500, "d"), (400, "cd"), (100, "c"), (90, "xc"), (50, "l"), (40, "xl"), (10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i")]
    out = ""
    for value, symbol in pairs:
        while number >= value:
            out += symbol
            number -= value
    return out


class AssemblerAgent(BaseAgent):
    name = "assembler"

    def run(self, brief: BookBrief, plan: BookPlan, chapters: list[ChapterDraft], memory: MemoryRegistry) -> BookArtifacts:
        run_dir = settings.book_path / memory.run_id
        run_dir.mkdir(parents=True, exist_ok=True)
        base_name = self._artifact_base_name(brief, plan)
        chapters = self._prepare_chapters(chapters)
        docx_path = run_dir / f"{base_name}.docx"
        pdf_path = run_dir / f"{base_name}.pdf"
        json_path = run_dir / f"{base_name}-manuscript.json"
        manuscript = self._manuscript_payload(brief, plan, chapters, memory)
        manuscript["artifact_base_name"] = base_name
        json_path.write_text(json.dumps(manuscript, indent=2, default=str), encoding="utf-8")
        legacy_json_path = run_dir / "manuscript.json"
        legacy_json_path.write_text(json.dumps(manuscript, indent=2, default=str), encoding="utf-8")
        self._write_docx(docx_path, brief, plan, chapters, memory)
        self._write_pdf(pdf_path, brief, plan, chapters, memory)
        artifacts = BookArtifacts(
            run_id=memory.run_id,
            docx_path=docx_path,
            pdf_path=pdf_path,
            manuscript_json_path=json_path,
            trace_path=self.trace.path,
        )
        self.log_output("book_assembled", artifacts)
        return artifacts

    def _artifact_base_name(self, brief: BookBrief, plan: BookPlan) -> str:
        context_words = " ".join(re.findall(r"[A-Za-z0-9]+", brief.additional_context)[:8])
        raw = " ".join(part for part in [plan.book_title, brief.reader_profile, brief.tone.value, context_words] if part)
        slug = re.sub(r"[^A-Za-z0-9]+", "-", raw).strip("-").lower()
        slug = re.sub(r"-{2,}", "-", slug)
        return slug[:96] or "generated-book"

    def _front_matter(self, brief: BookBrief, plan: BookPlan) -> list[tuple[str, str]]:
        half_context = self._context_sentence(brief, "half-title")
        foreword_context = self._context_sentence(brief, "foreword")
        return [
            ("Half-title", f"{plan.book_title}\n\nA focused edition shaped for {brief.reader_profile.lower()} readers.{half_context}"),
            ("Title page", f"{plan.book_title}\n{plan.subtitle}\n\nGenerated Edition"),
            (
                "Copyright page",
                f"Copyright (c) {date.today().year}. ISBN: 000-0-0000000-0.\nEdition: Generated assessment edition.\nRights notice: all generated text should be reviewed before commercial publication.\nCIP block placeholder: cataloging data may be inserted by the publisher.\nProduction note: this manuscript was assembled from structured agent outputs, persistent memory, and deterministic document rendering.",
            ),
            ("Dedication", f"For the reader who came to {brief.topic.lower()} with a real question and enough curiosity to stay with the answer."),
            ("Epigraph", f"Every useful book begins by listening to its reader; this one listens for {brief.tone.value.lower()} clarity."),
            (
                "Foreword",
                f"This {brief.genre.lower()} is designed for {brief.reader_profile.lower()} and keeps a {brief.tone.value.lower()} voice across the full reading experience. The pages ahead preserve the user's context instead of wandering into a generic treatment of {brief.topic.lower()}.{foreword_context}",
            ),
            (
                "Preface",
                f"The purpose of this edition is direct: turn the prompt into a coherent book with continuity, structure, and a consistent voice. Each section is built to serve the topic named by the user, while the surrounding matter gives the manuscript the shape of a finished publication.",
            ),
            ("Introduction", f"Begin with the central promise: {brief.topic} will be handled for {brief.reader_profile.lower()} in a {brief.tone.value.lower()} style. The chapters develop that promise through ordered progression, callbacks, and a final assembly pass that removes exact repetition."),
        ]

    def _back_matter(self, brief: BookBrief, chapters: list[ChapterDraft], memory: MemoryRegistry) -> list[tuple[str, str]]:
        snapshot = memory.load()
        glossary = "\n".join(f"{concept.name}: {concept.definition}" for concept in snapshot.concepts[:80]) or "Key terms are introduced in context."
        references = self._references(chapters)
        context = self._context_sentence(brief, "afterword")
        return [
            ("Afterword", f"The book closes by returning to the reader's original need. {brief.topic} has been shaped into a sequence that can be reread, revised, and extended without losing the tone requested at the start.{context}"),
            ("Appendix", f"Use this appendix as a practical companion: review the main chapter sequence, identify the most useful section, note one question that remains, and mark any passage that should be customized before publication."),
            ("Glossary", glossary),
            ("References", references),
            ("About the author", f"This book was generated by a modular AI production system that plans, researches, writes, humanizes, edits, checks, remembers, evaluates, and assembles manuscripts from a user brief."),
            ("Back-cover copy", f"{brief.topic} gives {brief.reader_profile.lower()} a {brief.tone.value.lower()} path through the subject named in the prompt. Built from the user's context and refined through multiple agent passes, it is designed to feel coherent from half-title to final cover copy."),
        ]

    def _context_sentence(self, brief: BookBrief, surface: str) -> str:
        if not brief.additional_context.strip():
            return ""
        context = brief.additional_context.strip()
        if surface == "half-title":
            return f" The edition begins with the user's requested context in view: {context}"
        if surface == "foreword":
            return f" The guiding brief specifically points the work toward: {context}"
        if surface == "afterword":
            return f" The closing pages return to the original instruction: {context}"
        return f" Context supplied by the user: {context}"

    def _prepare_chapters(self, chapters: list[ChapterDraft]) -> list[ChapterDraft]:
        seen_sentences: set[str] = set()
        prepared: list[ChapterDraft] = []
        for chapter in chapters:
            body = self._remove_repeated_sentences(chapter.body, seen_sentences)
            prepared.append(chapter.model_copy(update={"body": body, "word_count": len(body.split())}))
        return prepared

    def _remove_repeated_sentences(self, text: str, seen: set[str]) -> str:
        paragraphs: list[str] = []
        for paragraph in [item.strip() for item in text.split("\n\n") if item.strip()]:
            kept: list[str] = []
            for sentence in self._split_sentences(paragraph):
                key = " ".join(sentence.lower().split())
                if key and key not in seen:
                    seen.add(key)
                    kept.append(sentence)
            if kept:
                paragraphs.append(" ".join(kept))
        return "\n\n".join(paragraphs)

    def _split_sentences(self, paragraph: str) -> list[str]:
        sentences: list[str] = []
        buffer: list[str] = []
        for char in paragraph:
            buffer.append(char)
            if char in ".!?":
                sentence = "".join(buffer).strip()
                if sentence:
                    sentences.append(sentence)
                buffer = []
        remainder = "".join(buffer).strip()
        if remainder:
            sentences.append(remainder)
        return sentences

    def _references(self, chapters: list[ChapterDraft]) -> str:
        sources: dict[str, Source] = {}
        for chapter in chapters:
            for source in chapter.citations:
                sources[source.source_id] = source
        if not sources:
            return "No external references were used."
        return "\n".join(
            f"{src.source_id}. {src.title}. {src.publisher or ''}. {src.url or ''}".strip()
            for src in sources.values()
        )

    def _write_docx(self, path: Path, brief: BookBrief, plan: BookPlan, chapters: list[ChapterDraft], memory: MemoryRegistry) -> None:
        doc = Document()
        section = doc.sections[0]
        section.top_margin = Inches(0.8)
        section.bottom_margin = Inches(0.8)
        section.left_margin = Inches(0.9)
        section.right_margin = Inches(0.9)
        self._add_docx_page_border(section)
        self._add_footer_page_number(section, roman_front=True)

        for title, body in self._front_matter(brief, plan):
            if title == "Title page":
                self._add_docx_title_page(doc, brief, plan)
                doc.add_page_break()
                continue
            doc.add_heading(title, level=1)
            for paragraph in body.split("\n"):
                doc.add_paragraph(paragraph)
            doc.add_page_break()

        doc.add_heading("Table of Contents", level=1)
        doc.add_paragraph(f"This table of contents maps the full {brief.genre.lower()} structure for {brief.reader_profile.lower()} and keeps the requested context visible through the chapter order.")
        for chapter in chapters:
            doc.add_paragraph(f"Chapter {chapter.chapter_number}: {chapter.title}")
        for title, _ in self._back_matter(brief, chapters, memory):
            doc.add_paragraph(title)
        doc.add_page_break()

        body_section = doc.add_section(WD_SECTION.NEW_PAGE)
        self._add_docx_page_border(body_section)
        self._add_footer_page_number(body_section, roman_front=False)
        for chapter in chapters:
            doc.add_heading(f"Chapter {chapter.chapter_number}: {chapter.title}", level=1)
            for paragraph in chapter.body.split("\n\n"):
                doc.add_paragraph(paragraph)
            doc.add_page_break()

        for title, body in self._back_matter(brief, chapters, memory):
            doc.add_heading(title, level=1)
            for paragraph in body.split("\n"):
                doc.add_paragraph(paragraph)
            doc.add_page_break()
        doc.save(path)

    def _add_docx_title_page(self, doc: Document, brief: BookBrief, plan: BookPlan) -> None:
        section = doc.sections[-1]
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(0.85)

        self._docx_centered_text(doc, "GENERATED EDITION", size=10, bold=True, space_after=72)
        self._docx_centered_text(doc, plan.book_title.upper(), size=30, bold=True, font="Georgia", space_after=12)
        if plan.subtitle:
            self._docx_centered_text(doc, plan.subtitle, size=15, italic=True, font="Georgia", space_after=40)

        self._docx_centered_text(doc, f"A {brief.genre} for {brief.reader_profile}", size=12, font="Calibri", space_after=8)
        self._docx_centered_text(doc, f"Tone: {brief.tone.value}", size=11, font="Calibri", space_after=96)

        rule = doc.add_paragraph()
        rule.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = rule.add_run("------------")
        run.font.name = "Georgia"
        run.font.size = Pt(12)

        self._docx_centered_text(doc, "Created by the Agentic Book Generation Pipeline", size=10, font="Calibri", space_before=18, space_after=6)
        self._docx_centered_text(doc, str(date.today().year), size=10, font="Calibri")

    def _docx_centered_text(
        self,
        doc: Document,
        text: str,
        size: int,
        bold: bool = False,
        italic: bool = False,
        font: str = "Calibri",
        space_before: int = 0,
        space_after: int = 0,
    ) -> None:
        paragraph = doc.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.space_before = Pt(space_before)
        paragraph.paragraph_format.space_after = Pt(space_after)
        run = paragraph.add_run(text)
        run.bold = bold
        run.italic = italic
        run.font.name = font
        run.font.size = Pt(size)

    def _add_footer_page_number(self, section, roman_front: bool) -> None:
        footer = section.footer.paragraphs[0]
        footer.alignment = 1
        if roman_front:
            footer.add_run("Front matter page ")
        else:
            footer.add_run("Page ")
        fld = OxmlElement("w:fldSimple")
        fld.set(qn("w:instr"), "PAGE")
        footer._p.append(fld)

    def _add_docx_page_border(self, section) -> None:
        sect_pr = section._sectPr
        existing = sect_pr.find(qn("w:pgBorders"))
        if existing is not None:
            sect_pr.remove(existing)
        borders = OxmlElement("w:pgBorders")
        borders.set(qn("w:offsetFrom"), "page")
        for side in ["top", "left", "bottom", "right"]:
            border = OxmlElement(f"w:{side}")
            border.set(qn("w:val"), "single")
            border.set(qn("w:sz"), "12")
            border.set(qn("w:space"), "24")
            border.set(qn("w:color"), "8A96A8")
            borders.append(border)
        sect_pr.append(borders)

    def _write_pdf(self, path: Path, brief: BookBrief, plan: BookPlan, chapters: list[ChapterDraft], memory: MemoryRegistry) -> None:
        doc = SimpleDocTemplate(str(path), pagesize=LETTER, rightMargin=54, leftMargin=54, topMargin=54, bottomMargin=54)
        styles = getSampleStyleSheet()
        title_styles = self._pdf_title_styles()
        story = []
        for title, body in self._front_matter(brief, plan):
            if title == "Title page":
                story.extend(self._pdf_title_page(brief, plan, title_styles))
                story.append(PageBreak())
                continue
            story.append(Paragraph(title, styles["Title"]))
            story.append(Spacer(1, 12))
            for paragraph in body.split("\n"):
                story.append(Paragraph(paragraph, styles["BodyText"]))
                story.append(Spacer(1, 8))
            story.append(PageBreak())
        story.append(Paragraph("Table of Contents", styles["Title"]))
        story.append(Paragraph(f"This table of contents maps the full {brief.genre.lower()} structure for {brief.reader_profile.lower()} and keeps the requested context visible through the chapter order.", styles["BodyText"]))
        story.append(Spacer(1, 10))
        for chapter in chapters:
            story.append(Paragraph(f"Chapter {chapter.chapter_number}: {chapter.title}", styles["BodyText"]))
        for title, _ in self._back_matter(brief, chapters, memory):
            story.append(Paragraph(title, styles["BodyText"]))
        story.append(PageBreak())
        for chapter in chapters:
            story.append(Paragraph(f"Chapter {chapter.chapter_number}: {chapter.title}", styles["Heading1"]))
            for paragraph in chapter.body.split("\n\n"):
                story.append(Paragraph(paragraph, styles["BodyText"]))
                story.append(Spacer(1, 8))
            story.append(PageBreak())
        for title, body in self._back_matter(brief, chapters, memory):
            story.append(Paragraph(title, styles["Heading1"]))
            for paragraph in body.split("\n"):
                story.append(Paragraph(paragraph, styles["BodyText"]))
                story.append(Spacer(1, 8))
            story.append(PageBreak())
        doc.build(story, onFirstPage=self._number_pdf, onLaterPages=self._number_pdf)

    def _pdf_title_styles(self) -> dict[str, ParagraphStyle]:
        return {
            "edition": ParagraphStyle(
                "TitleEdition",
                fontName="Helvetica-Bold",
                fontSize=9,
                leading=12,
                alignment=TA_CENTER,
                spaceAfter=70,
                textColor="#4E5F70",
            ),
            "title": ParagraphStyle(
                "BookTitle",
                fontName="Times-Bold",
                fontSize=32,
                leading=38,
                alignment=TA_CENTER,
                spaceAfter=14,
            ),
            "subtitle": ParagraphStyle(
                "BookSubtitle",
                fontName="Times-Italic",
                fontSize=15,
                leading=20,
                alignment=TA_CENTER,
                spaceAfter=44,
                textColor="#344154",
            ),
            "meta": ParagraphStyle(
                "TitleMeta",
                fontName="Helvetica",
                fontSize=11,
                leading=16,
                alignment=TA_CENTER,
                spaceAfter=8,
                textColor="#344154",
            ),
            "imprint": ParagraphStyle(
                "TitleImprint",
                fontName="Helvetica",
                fontSize=9,
                leading=13,
                alignment=TA_CENTER,
                textColor="#5A6878",
            ),
        }

    def _pdf_title_page(self, brief: BookBrief, plan: BookPlan, styles: dict[str, ParagraphStyle]) -> list:
        return [
            Spacer(1, 72),
            Paragraph("GENERATED EDITION", styles["edition"]),
            Paragraph(plan.book_title.upper(), styles["title"]),
            Paragraph(plan.subtitle or "&nbsp;", styles["subtitle"]),
            Paragraph(f"A {brief.genre} for {brief.reader_profile}", styles["meta"]),
            Paragraph(f"Tone: {brief.tone.value}", styles["meta"]),
            Spacer(1, 86),
            Paragraph("------------", styles["meta"]),
            Spacer(1, 16),
            Paragraph("Created by the Agentic Book Generation Pipeline", styles["imprint"]),
            Paragraph(str(date.today().year), styles["imprint"]),
        ]

    def _number_pdf(self, canvas, doc) -> None:
        canvas.saveState()
        canvas.setStrokeColorRGB(0.54, 0.59, 0.66)
        canvas.setLineWidth(1.1)
        canvas.rect(30, 30, LETTER[0] - 60, LETTER[1] - 60)
        canvas.setFont("Helvetica", 9)
        page = doc.page
        label = roman(page) if page <= 11 else str(page - 11)
        canvas.drawCentredString(LETTER[0] / 2, 28, label)
        canvas.restoreState()

    def _manuscript_payload(self, brief: BookBrief, plan: BookPlan, chapters: list[ChapterDraft], memory: MemoryRegistry) -> dict:
        return {
            "brief": brief.model_dump(),
            "plan": plan.model_dump(),
            "front_matter": self._front_matter(brief, plan),
            "chapters": [chapter.model_dump() for chapter in chapters],
            "back_matter": self._back_matter(brief, chapters, memory),
            "memory": memory.load().model_dump(),
        }
