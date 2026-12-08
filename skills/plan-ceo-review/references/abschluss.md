# Abschluss — Required Outputs, Completion Summary, Plan File Report, Review Chaining

> Teil von `plan-ceo-review` (ausgelagert in v1.3.0, 2026-12-08). **Wann lesen:** nach der Outside Voice (bzw. nach
> Section 11, wenn sie übersprungen wurde), bevor du die Required Outputs schreibst — in jedem der vier Review-Modi.
> Die Kurzliste der Pflicht-Outputs steht in `SKILL.md`; hier stehen Vorlagen und Abläufe im Wortlaut.

## Inhalt
- Required Outputs (NOT in scope, What already exists, Dream state delta, Error & Rescue Registry, Failure Modes Registry,
  TODOS.md updates, Scope Expansion Decisions, Diagrams, Stale Diagram Audit)
- Implementation Tasks (Markdown-Vorlage)
- Completion Summary (Kasten) · Unresolved Decisions
- Handoff Note Cleanup
- Plan File Review Report (Detect, Generate, Write — delete-then-append)
- Next Steps — Review Chaining
- docs/designs Promotion

## Required Outputs

### "NOT in scope" section
List work considered and explicitly deferred, with one-line rationale each.

### "What already exists" section
List existing code/flows that partially solve sub-problems and whether the plan reuses them.

### "Dream state delta" section
Where this plan leaves us relative to the 12-month ideal.

### Error & Rescue Registry (from Section 2)
Complete table of every method that can fail, every exception class, rescued status, rescue action, user impact.

### Failure Modes Registry
```
  CODEPATH | FAILURE MODE   | RESCUED? | TEST? | USER SEES?     | LOGGED?
  ---------|----------------|----------|-------|----------------|--------
```
Any row with RESCUED=N, TEST=N, USER SEES=Silent → **CRITICAL GAP**.

### TODOS.md updates
Present each potential TODO as its own question (up to 4 independent TODOs per AskUserQuestion call). Never merge TODOs — one per question. Never silently skip this step.

For each TODO, describe:
* **What:** One-line description of the work.
* **Why:** The concrete problem it solves or value it unlocks.
* **Pros:** What you gain by doing this work.
* **Cons:** Cost, complexity, or risks of doing it.
* **Context:** Enough detail that someone picking this up in 3 months understands the motivation, the current state, and where to start.
* **Effort estimate:** S/M/L/XL (human team) → with CC: S→S, M→S, L→M, XL→L
* **Priority:** P1/P2/P3
* **Depends on / blocked by:** Any prerequisites or ordering constraints.

Then present options: **A)** Add to TODOS.md **B)** Skip — not valuable enough **C)** Build it now in this PR instead of deferring.

### Scope Expansion Decisions (EXPANSION and SELECTIVE EXPANSION only)
For EXPANSION and SELECTIVE EXPANSION modes: expansion opportunities and delight items were surfaced and decided in Step 0D (opt-in/cherry-pick ceremony). The decisions are persisted in the CEO plan document. Reference the CEO plan for the full record. Do not re-surface them here — list the accepted expansions for completeness:
* Accepted: {list items added to scope}
* Deferred: {list items sent to TODOS.md}
* Skipped: {list items rejected}

### Diagrams (mandatory, produce all that apply)
1. System architecture
2. Data flow (including shadow paths)
3. State machine
4. Error flow
5. Deployment sequence
6. Rollback flowchart

### Stale Diagram Audit
List every ASCII diagram in files this plan touches. Still accurate?

## Implementation Tasks

Before closing this review, synthesize the findings above into a flat list of
build-actionable tasks. Each task derives from a specific finding — no padding.

### Markdown section (always emit)

```markdown
## Implementation Tasks
Synthesized from this review's findings. Each task derives from a specific
finding above. Run with Claude Code or Codex; checkbox as you ship.

- [ ] **T1 (P1, human: ~2h / CC: ~15min)** — <component> — <imperative title>
  - Surfaced by: <section name> — <specific finding text or line reference>
  - Files: <paths to touch>
  - Verify: <test command or manual check>
- [ ] **T2 (P2, human: ~30min / CC: ~5min)** — ...
```

Rules:
- P1 blocks ship; P2 should land same branch; P3 is a follow-up TODO.
- If a finding produced no actionable task, do not invent one.
- If a section had zero findings, emit `_No new tasks from <section>._`
- Effort uses the human/CC dual scale from the preamble.

### Completion Summary
```
  +====================================================================+
  |            MEGA PLAN REVIEW — COMPLETION SUMMARY                   |
  +====================================================================+
  | Mode selected        | EXPANSION / SELECTIVE / HOLD / REDUCTION     |
  | System Audit         | [key findings]                              |
  | Step 0               | [mode + key decisions]                      |
  | Section 1  (Arch)    | ___ issues found                            |
  | Section 2  (Errors)  | ___ error paths mapped, ___ GAPS            |
  | Section 3  (Security)| ___ issues found, ___ High severity         |
  | Section 4  (Data/UX) | ___ edge cases mapped, ___ unhandled        |
  | Section 5  (Quality) | ___ issues found                            |
  | Section 6  (Tests)   | Diagram produced, ___ gaps                  |
  | Section 7  (Perf)    | ___ issues found                            |
  | Section 8  (Observ)  | ___ gaps found                              |
  | Section 9  (Deploy)  | ___ risks flagged                           |
  | Section 10 (Future)  | Reversibility: _/5, debt items: ___         |
  | Section 11 (Design)  | ___ issues / SKIPPED (no UI scope)          |
  +--------------------------------------------------------------------+
  | NOT in scope         | written (___ items)                          |
  | What already exists  | written                                     |
  | Dream state delta    | written                                     |
  | Error/rescue registry| ___ methods, ___ CRITICAL GAPS              |
  | Failure modes        | ___ total, ___ CRITICAL GAPS                |
  | TODOS.md updates     | ___ items proposed                          |
  | Scope proposals      | ___ proposed, ___ accepted (EXP + SEL)      |
  | CEO plan             | written / skipped (HOLD/REDUCTION)           |
  | Outside voice        | ran (codex/claude) / skipped                 |
  | Lake Score           | X/Y recommendations chose complete option   |
  | Diagrams produced    | ___ (list types)                            |
  | Stale diagrams found | ___                                         |
  | Unresolved decisions | ___ (listed below)                          |
  +====================================================================+
```

### Unresolved Decisions
If any AskUserQuestion goes unanswered, note it here. Never silently default.

## Handoff Note Cleanup

After producing the Completion Summary, clean up any handoff notes for this branch —
the review is complete and the context is no longer needed. If a handoff note for
this branch exists in the project (`*-ceo-handoff-*.md`), move it into the project's `_archive_*` folder
(create `_archive_ceo-handoff/` if there is none). Do not delete it. *(des Nutzers Regel „Archivieren statt löschen“; auf netcup fragt jedes `rm` nach.)*

## Plan File Review Report

After producing the Completion Summary, also update the **plan file** itself so
review status is visible to anyone reading the plan.

### Detect the plan file

1. Check if there is an active plan file in this conversation (the host provides plan file
   paths in system messages — look for plan file references in the conversation context).
2. If not found, skip this section silently — not every review runs in plan mode.

### Generate the report

Derive the report from the Completion Summary you just produced.

Produce this markdown table:

```markdown
## REVIEW REPORT

| Review | Trigger | Why | Status | Findings |
|--------|---------|-----|--------|----------|
| CEO Review | `/plan-ceo-review` | Scope & strategy | {clean / issues_open} | {scope_proposed} proposals, {scope_accepted} accepted, {scope_deferred} deferred — or for HOLD/REDUCTION: "mode: {mode}, {critical_gaps} critical gaps" |
| Outside Voice | (within this review) | Independent 2nd opinion | {ran (codex/claude) / skipped} | {tension points or "no tension"} |
```

Below the table, add these lines (omit any that are empty/not applicable):

- **CROSS-MODEL:** (only if the outside voice ran) — overlap/tension analysis
- **UNRESOLVED:** total unresolved decisions from this review
- **VERDICT:** one line, e.g. "CEO REVIEW CLEAR — ready to implement" or "ISSUES OPEN — {N} unresolved decisions".

### Write to the plan file

**PLAN MODE EXCEPTION — ALWAYS RUN:** This writes to the plan file, which is the one
file you are allowed to edit in plan mode. The plan file review report is part of the
plan's living status.

The report must always be the LAST section of the plan file — never mid-file.
Use a single delete-then-append flow:

1. Read the plan file (Read tool) to see its full current content. Search the read
   output for a `## REVIEW REPORT` heading anywhere in the file.
2. If found, use the Edit tool to DELETE the entire existing section. Match from
   `## REVIEW REPORT` through either the next `## ` heading or end of
   file, whichever comes first. Replace with the empty string. This applies
   regardless of where the section currently lives — mid-file deletion is
   intentional, not a special case. If the Edit fails (e.g., concurrent edit
   changed the content), re-read the plan file and retry once.
3. After the delete (or skipped, if no section existed), append the new
   `## REVIEW REPORT` section at the END of the file. Use the Edit
   tool to match the file's current last paragraph and add the section after it,
   or use Write to re-emit the whole file with the section at the end.
4. Verify with the Read tool that `## REVIEW REPORT` is the last
   `## ` heading in the file before continuing. If it isn't, repeat steps
   2-3 once.

Do NOT replace the section in place. The "replace mid-file" path is what allowed
prior versions to leave the report mid-file when an older report already lived
there — the user then sees a plan whose review report is not at the bottom and
(correctly) rejects it.

## Next Steps — Review Chaining

After the Completion Summary, recommend the next review(s) based on what this CEO review discovered. If this review expanded scope or changed architectural direction, recommend a technical review of the updated plan (e.g. `/review` or `/quick-review`) before implementation. If UI scope was detected (Section 11 not skipped), recommend a design pass (e.g. `/design-shotgun` for exploration, `/design-html` to build, and post-implementation the Design-Tor from `~/.claude/rules/design-qualitaet.md` — `visual_sheet.mjs --pruefen`, Anti-KI-Checkliste — plus `/a11y-check`; `/ui-critique` only as code-level supplement). In SCOPE REDUCTION mode, skip the design recommendation.

Use AskUserQuestion to present the next step. Include only applicable options:
- **A)** Run a technical review of the updated plan next
- **B)** Run a design pass next (only if UI scope detected)
- **C)** Skip — I'll handle reviews manually
- **D)** Write the executable implementation plan now — switch to PLAN SCHREIBEN mode (only if the review produced accepted scope / Implementation Tasks but no step-by-step plan document exists yet)

## docs/designs Promotion (EXPANSION and SELECTIVE EXPANSION only)

At the end of the review, if the vision produced a compelling feature direction, offer to promote the CEO plan to a design doc. AskUserQuestion:

"The vision from this review produced {N} accepted scope expansions. Want to promote it to a design doc in the repo?"
- **A)** Promote to `docs/designs/{FEATURE}.md` (committed to repo, visible to the team)
- **B)** Keep in `docs/ceo-plans/` only
- **C)** Skip

If promoted, copy the CEO plan content to `docs/designs/{FEATURE}.md` (create the directory if needed) and update the `status` field in the original CEO plan from `ACTIVE` to `PROMOTED`.
