# Mode: PLAN SCHREIBEN — Authoring Workflow (Details)

> Teil von `plan-ceo-review` (ausgelagert in v1.3.0, 2026-12-08). **Wann lesen:** sobald PLAN SCHREIBEN gewählt ist
> (Step 0F, Option D im Review Chaining oder „schreib den Plan“), nach dem System Audit, Steps 0A–0C-bis, 0F und 0E, bevor du die
> erste Zeile des Plans schreibst. Die Kurzform steht in `SKILL.md`.

## Inhalt
- Authoring Posture (Scope check)
- File Structure First
- Task Right-Sizing (Vertical slice, Refactor first, Broad rename in drei Schritten, Bite-sized steps)
- Plan File Layout (Kopf, Global Constraints, Task-Vorlage)
- No Placeholders
- Authoring Self-Review (inkl. Kriterien-Gegenprobe)
- Checkpoint Discipline for Execution
- Handoff (inkl. EXIT PLAN MODE GATE in plan mode)

## Mode: PLAN SCHREIBEN — Authoring Workflow

(geerntet aus superpowers:writing-plans + executing-plans v6.1.1, 2026-07-21)

The four review modes critique an existing plan. PLAN SCHREIBEN writes one. Enter this
mode when the user selects it at 0F, picks option D in Review Chaining, or asks for an
implementation plan when none exists. The pre-review system audit, Steps 0A-0C-bis, 0F and 0E still
run first (0D and 0D-POST do not apply) — the premise challenge and the user-approved 0C-bis approach are the plan's
foundation. Review sections 1-11 do not run; this workflow replaces them.

**Do NOT implement anything in this mode. The plan file is the only deliverable.**
Execution happens after the skill completes (see Handoff).

### Authoring Posture

Write the plan for an engineer with zero context for this codebase and questionable
taste: a skilled developer who knows almost nothing about the toolset or problem
domain, and doesn't know good test design. Document everything they need — which files
to touch per task, the actual code, how to test it, which docs to check. DRY. YAGNI.
TDD. Frequent commits.

**Scope check:** if the goal spans multiple independent subsystems, split into one plan
per subsystem — each plan must produce working, testable software on its own.

### File Structure First

Before defining tasks, map which files get created or modified and what each is
responsible for — decomposition decisions get locked in here.
- One clear responsibility per file. Prefer smaller, focused files: you reason best
  about code you can hold in context at once, and edits on focused files are more reliable.
- Files that change together live together. Split by responsibility, not technical layer.
- In existing codebases follow established patterns; don't unilaterally restructure.
  If a file you're modifying has grown unwieldy, planning a split is reasonable.

### Task Right-Sizing

A task is the smallest unit that carries its own test cycle and is worth a fresh
reviewer's gate. Fold setup, configuration, scaffolding, and documentation steps into
the task whose deliverable needs them; split only where a reviewer could meaningfully
reject one task while approving its neighbor. Each task ends with an independently
testable deliverable.

*(Die drei folgenden Punkte geerntet aus mattpocock/skills fe3b143, MIT, 2026-12-01)*
- **Vertical slice, not layer:** each task runs one narrow path through every affected
  layer (data, logic, UI or CLI, test) and can be demonstrated on its own. Check per task:
  "What can the user see or run after this task?" No answer → it is a layer task; re-cut.
- **Refactor first, then build:** a preparatory refactor that makes the real change easy
  is its own task, placed first.
- **Broad rename (path, name, field with many users) in three steps:** add the new next to
  the old, move users over in batches, remove the old only when no user is left. In
  der Nutzer's setup the non-synced `settings.json`, cron and Windows tasks of the other machine
  count as users: the old stays until "Setup PC" or netcup has confirmed the switch.

**Bite-sized steps — one action per step (2-5 minutes):** "Write the failing test" /
"Run it, confirm it fails" / "Implement the minimal code" / "Run tests, confirm pass" /
"Commit" — that is five steps, not one.

### Plan File Layout

Save to `docs/plans/YYYY-MM-DD-<feature-slug>.md` in the project (user preference for
location overrides). In plan mode the plan file is the only file you may write: author the
implementation plan in the plan file and save it to `docs/plans/…` right after ExitPlanMode. Header:

```markdown
# [Feature] Implementation Plan

**Goal:** [one sentence]
**Architecture:** [2-3 sentences — the approved 0C-bis approach]
**Tech Stack:** [key technologies/libraries]
**Test seams:** [from the office-hours design doc, if one exists — otherwise agree them with the user before Task 1]
**Out of scope:** [from the design doc or the "NOT in scope" list — one line each]

## Global Constraints
[Project-wide requirements — version floors, dependency limits, naming rules,
platform requirements — one line each, exact values copied verbatim. Every task's
requirements implicitly include this section.]
```

Task structure — every task, no exceptions:

```markdown
### Task N: [Component Name]

**Files:**
- Create: `exact/path/to/file.py`
- Modify: `exact/path/to/existing.py:123-145`
- Test: `tests/exact/path/to/test_file.py`

**Interfaces:**
- Consumes: [what this task uses from earlier tasks — exact signatures]
- Produces: [what later tasks rely on — exact function names, parameter and
  return types]

**Blocked by:** Task N, … | none

- [ ] **Step 1: Write the failing test** — actual test code block
- [ ] **Step 2: Run it** — exact command, expected: FAIL with "[message]"
- [ ] **Step 3: Minimal implementation** — actual code block
- [ ] **Step 4: Run it** — exact command, expected: PASS
- [ ] **Step 5: Commit** — exact `git add` paths + `git commit -m "..."`
```

### No Placeholders

These are plan failures — never write them:
- "TBD", "TODO", "implement later", "fill in details"
- "Add appropriate error handling" / "add validation" / "handle edge cases"
- "Write tests for the above" without the actual test code
- "Similar to Task N" — repeat the code; the engineer may read tasks out of order
- Steps that describe what to do without showing how (code blocks required for code steps)
- References to types, functions, or methods not defined in any task

### Authoring Self-Review

After writing the complete plan, check it against the spec/goal with fresh eyes — a
checklist you run yourself, no subagent needed:
1. **Spec coverage:** can you point to a task for every requirement? List gaps, add tasks.
2. **Placeholder scan:** search the plan for the patterns above. Fix them.
3. **Type consistency:** do signatures and names in later tasks match earlier
   definitions? `clearLayers()` in Task 3 but `clearFullLayers()` in Task 7 is a bug.
4. **Criteria counter-check** *(geerntet aus mattpocock/skills fe3b143, MIT, 2026-12-01)*:
   for every acceptance criterion name the observation that would refute it, and check
   that it is not already met at the starting state. A criterion that already holds
   before the work, can only be met by another task, or just restates the request
   checks nothing — rewrite it.

Fix issues inline and move on — no re-review loop. Optionally run the Spec Review Loop
(defined in `SKILL.md`, section "Spec Review Loop"; subagent + max 3 iterations) on the plan file. Calibrate that
reviewer for plans: only flag what would cause real implementation problems — an
implementer building the wrong thing or getting stuck is an issue; wording and stylistic
preferences are not. Approve unless there are serious gaps.

### Checkpoint Discipline for Execution

Write these rules into the plan file itself (short section after Global Constraints), so
the executing session — this one later, or a fresh one — inherits them:
- **Critical pre-read:** before executing, re-read the plan critically; raise concerns
  with the user BEFORE starting, not mid-task. If the user then updates the plan,
  re-read again.
- **Checkpoints between batches:** after each task (or small batch), report: done /
  verification results / what's next. A real review point, not a formality.
- **Abort criteria — STOP and ask instead of guessing when:** a blocker appears
  (missing dependency, failing test, unclear instruction), the plan has critical gaps
  preventing a start, or verification fails repeatedly. Don't force through blockers.
- **Plan drift:** if reality contradicts the plan mid-execution, stop and update the
  plan file first, then continue — the plan file stays the source of truth.
- Never skip a verification step because the previous ones passed.

### Handoff

After saving: "Plan complete and saved to `docs/plans/<file>.md`." Offer via
AskUserQuestion: **A)** Execute now (this session, checkpoint discipline above)
**B)** Stop here — execute in a fresh session later **C)** Run a review mode on the
written plan first (HOLD SCOPE for maximum rigor).

If running in plan mode, the EXIT PLAN MODE GATE still applies: write a short
`## REVIEW REPORT` into the plan-mode plan file: the Status / Findings table, a VERDICT line,
mode PLAN SCHREIBEN, the implementation-plan file path, and the handoff decision.
