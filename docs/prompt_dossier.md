# Prompt Dossier

## Planner Agent
Purpose: Generate outline, chapter structure, summaries, narrative flow, tone strategy, and callbacks.
Inputs: `BookBrief`.
Outputs: `BookPlan`.
Prompt: See `prompts/planner.md`.
Failure modes: vague brief, weak callback targets, tone limited to chapters.
Retry strategy: structured-output retry; deterministic fallback creates numbered chapter plans.
Why it works: it constrains the planner to architecture decisions only, leaving prose to later agents.

## Research Agent
Purpose: Retrieve grounded facts and citations.
Inputs: chapter plan, brief, local/vector corpus.
Outputs: `ResearchBundle`.
Prompt: See `prompts/researcher.md`.
Failure modes: sparse retrieval, irrelevant chunks, unsupported claims.
Retry strategy: reduce top-k expectations and return retrieval notes.
Why it works: it forbids invented references and makes citation metadata part of the contract.

## Writer Agent
Purpose: Draft chapters from outline, facts, and memory.
Inputs: brief, chapter plan, research bundle, memory snapshot.
Outputs: `ChapterDraft`.
Prompt: See `prompts/writer.md`.
Failure modes: continuity drift, uncited claims, tone flattening.
Retry strategy: structured retry, then offline chapter drafting using cited facts.
Why it works: the writer receives only the chapter it owns plus durable memory.

## Humanizer Agent
Purpose: Remove AI-style prose and improve rhythm, second-person narration, and callbacks.
Inputs: draft chapter and tonality fingerprint.
Outputs: revised `ChapterDraft`.
Prompt: See `prompts/humanizer.md`.
Failure modes: over-styling, meaning drift, banned phrases left in place.
Retry strategy: run phrase bans and rhythm cleanup in deterministic fallback.
Why it works: it separates voice repair from drafting, so style has a dedicated pass.

## Editor Agent
Purpose: Improve transitions, readability, and coherence.
Inputs: humanized draft and memory.
Outputs: edited `ChapterDraft`.
Prompt: See `prompts/editor.md`.
Failure modes: repetition, abrupt endings, unsupported additions.
Retry strategy: deduplicate paragraphs and add a closing action paragraph.
Why it works: it gives the editor a narrow quality-control mandate after humanization.

## Fact Checker Agent
Purpose: Validate claims and references.
Inputs: edited draft, citation list, memory.
Outputs: `FactCheckReport` plus softened chapter when needed.
Prompt: See `prompts/fact_checker.md`.
Failure modes: unsupported factual claims, fabricated bibliography entries.
Retry strategy: citation-or-soften policy with traceable findings.
Why it works: it treats factuality as a gate, not a stylistic suggestion.

## Memory Keeper Agent
Purpose: Persist facts, concepts, callbacks, tone profile, and decisions outside prompt context.
Inputs: final chapter drafts and pipeline events.
Outputs: updated `MemorySnapshot`.
Prompt: code-governed agent; no prose prompt required.
Failure modes: stale chapter numbers after insertion, callback drift.
Retry strategy: repair pipeline increments chapter-indexed memory.
Why it works: durable JSON memory makes continuity inspectable and editable.

## Assembler Agent
Purpose: Assemble publication-style DOCX/PDF with front matter, body, and back matter.
Inputs: brief, plan, final chapters, memory.
Outputs: DOCX, PDF, manuscript JSON.
Prompt: code-governed agent; no prose prompt required.
Failure modes: missing matter sections, broken numbering, stale references.
Retry strategy: full rebuild from structured manuscript state after repairs.
Why it works: document generation is deterministic and separated from creative generation.

