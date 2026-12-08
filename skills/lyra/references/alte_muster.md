<!-- bestand-ok: opus 4, sonnet 4, haiku 4.5, fable 5.1, budget_tokens, todowrite -->
# Alte Muster

Hebel und Fakten zu Modellgenerationen, die nicht mehr aktuell sind (Opus 4.7/4.8, Opus 5, Sonnet 5, Fable 5
und 5.1, GPT-5.x-Pins in Codex). Ausgelagert mit Lyra v5.2.0 am 2026-12-08. Nützlich nur, wenn ein Prompt
ausdrücklich für eines dieser Modelle gebaut wird oder ein alter Prompt migriert werden soll. Die Angaben
sind datierte Zitate und wurden bei der Auslagerung nicht neu geprüft. Für aktuelle Modelle gilt
`modelle_claude.md` bzw. `ziel_modelle.md`.

## Inhalt

1. Opus 4.7 / 4.8
2. Opus 5
3. Sonnet 5
4. Fable 5 / 5.1
5. Kompatibilitäts-Matrix der älteren Generationen
6. Codex/GPT-Verlauf (Pins und Modellstände bis 2026-12-01)

## 1. Opus 4.7 / 4.8

**Frontend-Variety-Steering** (bei Frontend-/Design-/Dashboard-Tasks für Opus 4.7): Opus 4.7 hat einen *persistenten* Design-Default (warmes Creme `#F4F1EA`, Serif-Display Georgia/Fraunces/Playfair, Terracotta/Amber-Akzent) — passt für Editorial/Hospitality, ist falsch für Dashboards/Dev-Tools/Fintech/Healthcare. Generische Verbote („kein Creme", „clean & minimal") verschieben nur auf eine andere fixe Palette statt Variety zu erzeugen. Zwei verlässliche Hebel:
1. **Konkrete Alternativ-Spec** — exakte Hex-Palette + Typo + Radius im Prompt; Opus 4.7 folgt Specs präzise.
2. **„Propose N options before building"** — Modell schlägt zuerst N Richtungen vor (je bg-hex / accent-hex / Typeface + 1-Zeiler), der Nutzer wählt, dann Implementierung. Ersetzt den weggefallenen `temperature`-Hebel für Design-Variety (siehe Anti-Pattern `temperature/top_p/top_k` in Phase 2).

**Verbositäts-Kalibrierung** (Claude 4.7-spezifisch):

- Pauschal „150–300 Wörter" **nur** wenn explizit kompakte Ausgabe gefordert.
- Sonst Anweisung: „Antworte konzise, überspringe nicht-essenziellen Kontext" — Modell kalibriert dann selbst.

| Aufgabe | Empfohlener Effort | Begründung |
|---------|---------------------|------------|
| Coding/Agentic auf Opus 4.7 / Opus 4.8 (Tool-Calling, Search) | `xhigh` | Offizieller Startpunkt (Doc) für diese Generation, nicht `high` |

**Opus-4.8-Default (2026-05-28, jetzt Legacy):** Effort-Default ist `high` auf **allen** Surfaces (API + Claude Code). Heißt: kein explizites `effort: "high"` mehr nötig auf 4.8 — nur abweichende Stufen (`xhigh`/`medium`/`low`) explizit setzen. Adaptive Thinking auf 4.8 ist besser bimodal (weniger verschwendete Thinking-Tokens bei gleichem Effort). **Tool-Triggering-Fix:** 4.8 überspringt seltener einen nötigen Tool-Call → der 4.7-Rat „Effort hochdrehen / explizit Tool-Use anweisen gegen Undertriggering" ist auf 4.8 meist obsolet.

**Coding/Agentic-Startpunkt (offizielle 4.8-Effort-Doc — gilt für Opus 4.7/4.8, NICHT für Opus 5; dort ist `high` der Startpunkt, siehe Opus-5-Block):** Trotz `high`-Default empfiehlt die Doc für Coding + Agentic-Workloads (repeated Tool-Calling, detaillierte Search, Knowledge-Base-Search) explizit mit `xhigh` zu **starten**; `high` ist das Minimum für intelligence-sensitive Workloads. Bei `xhigh`/`max` großzügiges `max_tokens` (Start 64k) setzen, damit das Modell über Subagents + Tool-Calls hinweg Raum hat. Step-down auf `medium`/`low` nur wenn Evals zeigen dass die niedrigere Stufe Qualität hält.

**Ultracode (Claude Code, Opus 4.8) — überholt, aktueller Stand in `claude_code.md` Abschnitt 6:** Im Effort-Menü von Claude Code erscheint `ultracode` — **kein eigener API-Effort-Level**. Es koppelt `xhigh` mit einer **stehenden Permission**, dass Claude Code Multi-Agent-Workflows (Dynamic Workflows) launchen darf, erteilt via Mid-Conversation-System-Message. Die API-Effort-Levels bleiben `low/medium/high/xhigh/max` (vollständige Menge). Für äquivalentes API-Verhalten: Orchestration-Mode via Mid-Conv-System-Message selbst bauen.

**Task Budgets** (Opus 4.7, **Beta**) — bei agentic Loops mit Token-Constraint einsetzen. Beta-Header `task-budgets-2026-03-13`, im Request:

```python
output_config = {
    "effort": "high",
    "task_budget": {"type": "tokens", "total": 64000},
}
```

Mindestens 20k Tokens — zu kleine Budgets erzeugen Refusal-ähnliches Verhalten. **Nicht** für open-ended Tasks setzen (Qualität geht vor Pacing). Distinkt von `max_tokens` (hartes Per-Request-Cap, das Modell sieht es nicht).

*Nicht verwechseln (seit 2026-08-07):* **Managed-Agents-Session-Budgets** sind ein dritter, separater Mechanismus — harter Spend-Cap pro Session zu Listenpreisen, die Session pausiert mit Stop-Reason `budget_reached` und läuft weiter, wenn das Budget geändert/entfernt wird. Gilt nur für Managed Agents, nicht für `task_budget` oder `max_tokens`.

*Opus 4.7 / 4.8* spawnen by default **zu wenig** → hochsteuern:

> „Spawn multiple subagents in the same turn when fanning out across items or reading multiple files. Do not spawn a subagent for work you can complete directly in a single response."

**Dynamic Workflows** (Claude Code, Opus 4.8, Research-Preview; überholt, aktueller Stand in `claude_code.md` Abschnitt 6): native Orchestrierung von zehn bis hunderten parallelen Subagents in einer Session — Claude plant, fächert auf, verifiziert Outputs vor Rückgabe. Bei echter Fan-Out-Parallelisierbarkeit in der CLI ist das der native Pfad statt manuellem Coordinator/Worker-Prompt-Bau. Für reine API-Workloads (kein Claude Code) bleibt das manuelle Routing oben. **Zugang über `ultracode`**: der Nutzer aktiviert Dynamic Workflows in Claude Code via Ultracode-Modus (Effort-Menü) — das setzt `xhigh` und erteilt die stehende Multi-Agent-Launch-Permission (Mid-Conv-System-Message). Lyra muss das nicht in den Prompt bauen; im Output bei echter Fan-Out-Parallelisierbarkeit auf Ultracode hinweisen.

*Versions-Fußnote:* Fast Mode auf Opus **4.7** ist seit 2026-07-24 entfernt, auf Opus **4.8** endet er am 2026-11-30. Empfehlungsziel ist Opus 5.5.

## 2. Opus 5

| Aufgabe | Empfohlener Effort | Begründung |
|---------|---------------------|------------|
| Coding/Agentic auf **Opus 5** | `high` (Default), **erst bei anspruchsvollem Coding/Agentic → `xhigh`** | Opus-5-Doc kehrt die 4.7/4.8-Regel um: „Start with `high`, the default", `xhigh` nur für demanding work, `max` wenn Task unbeschränkten Token-Spend rechtfertigt. `low`/`medium` **liberal als primärer Kosten-/Latenz-Hebel** wo Evals die Qualität halten. Effort-Settings **nicht von 4.8 portieren** → frischer Effort-Sweep. Quelle: [Effort §Recommended for Opus 5](https://platform.claude.com/docs/en/build-with-claude/effort) |
| Code-Review / Bug-Finding auf **Opus 5** | `low` oder `medium` für den Erst-Pass | Genauigkeit hält auf niedrigeren Stufen — schneller Pass zur Review-Zeit, gründlicher Pass später (Opus-5-Doc). Nicht pauschal `high` verbrennen |

**Opus-5-Default (2026-07-24, GA):** Opus 5 (`claude-opus-5`) ist des Nutzers neuer Top-Claude für **komplexes agentic Coding + Enterprise** (offizieller „start here"); Opus 4.8 ist damit Legacy. **Gleiche Request-Surface wie 4.8** — adaptive-only, `budget_tokens`/`temperature`/`top_p`/`top_k` → 400-Error, effort `low/medium/high/xhigh/max`. Effort-Default `high` auf **API + Claude Code** (claude.ai-Default explizit setzen). Preis wie 4.8 ($5/$25 pro MTok), 1M-Kontext, 128k Output (300k via Batch-Beta `output-300k-2026-03-24`), Knowledge-Cutoff Mai 2026. Coding/Agentic-Startpunkt: **`high` (Default), erst bei anspruchsvollem Coding/Agentic auf `xhigh`** — die 4.7/4.8-Regel „immer mit xhigh starten" gilt auf Opus 5 nicht mehr. Fable 5 bleibt höchste Capability (Long-Horizon/Orchestrierung).

**Opus-5-Verhaltens-Deltas 4.8→5 (v4.15, aus Migration-Guide + Opus-5-Prompting-Doc):**

| Delta | Konsequenz für den Prompt |
|---|---|
| **Thinking per Default AN** (4.8: aus, wenn kein `thinking`-Feld) | `max_tokens` bleibt hartes Limit über **Thinking + Response** → für Workloads die auf 4.8 ohne Thinking liefen neu kalibrieren. Bei `xhigh`/`max` großzügig ansetzen (Start 64k) |
| **`thinking:{type:"disabled"}` + Effort `xhigh`/`max` → 400-Error** | Disable nur bis Effort `high`. Pro Request validiert. Besser: Thinking anlassen, Kosten über niedrigeren Effort steuern |
| **Verifiziert + korrigiert sich selbst** | Verify-/Double-Check-Instruktionen **entfernen** (Anti-Pattern Phase 2), stattdessen Scope-Constraint |
| **Delegiert mehr an Subagents** | Delegation cappen statt hochsteuern (siehe „Subagent-Spawning") |
| **Längere Antworten + Deliverables, Effort kürzt sie nicht** | Länge/Narration/Deliverable explizit prompten (siehe „Verbositäts-Kalibrierung Opus 5") |
| **Web-Fetch-Tool NICHT verfügbar** (auf 4.8 ja) | Prompts/Pipelines die `web_fetch` voraussetzen brauchen eine Alternative — beim Modell-Routing mitdenken |
| **Cybersecurity-Safety-Classifier** — Cyber-Refusals können auf Opus 4.8 zurückfallen | Bei Security-nahen Workloads `fallbacks: "default"` einplanen (Beta-Header `server-side-fallback-2026-07-01`) — analog zur Fable-5-Refusal-Regel |
| **Min-Cacheable 512 Tokens** (4.8: 1024), **Mid-Conv-Tool-Changes** (Beta) | siehe Cache-Placement |
| **Effort-Settings nicht portierbar** | frischer Effort-Sweep auf eigenen Evals statt 4.8-Config übernehmen |
| Vision deutlich stärker (Chart/Doc/Diagramm, UI-Replikation) | prompt-seitige Vision-Workarounds aus Vorgänger-Prompts **re-validieren** — oft überflüssig; Tool-Use (Crop/Zoom) ist der kosteneffektivere Hebel als mehr Thinking |

Quellen: [Migration-Guide 4.8→5](https://platform.claude.com/docs/en/about-claude/models/migration-guide) · [Prompting Claude Opus 5](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5) · [Effort](https://platform.claude.com/docs/en/build-with-claude/effort) — alle 2026-07-24.

## 3. Sonnet 5

**Sonnet-5-Default (2026-06-30):** Sonnet 5 (native 1M-Kontext, „most agentic Sonnet yet", **$2/$10 pro MTok — seit 2026-08-10 Standardpreis**, die für den 01.09.2026 angekündigte Erhöhung auf $3/$15 entfällt) ist neuer Claude-Code/Free/Pro-Default. Prompting-Deltas ggü. Sonnet 4.6: **Adaptive Thinking ist per Default AN** (4.6 lief ohne Thinking), Effort kalibriert Response-Länge nach Task-Komplexität, `budget_tokens` **entfernt → 400-Error** (siehe Anti-Pattern Phase 2). Faustregel für Sonnet 5 wie Opus 4.8: bei **shallow reasoning auf komplexem Task zuerst Effort hochdrehen** (`high`→`xhigh`), nicht den Prompt umbauen. Sonnet 5 ist extrem literal — Scope explizit machen (jede Anweisung gilt nur wo sie steht, nicht still generalisiert). Quelle: [Introducing Claude Sonnet 5 (Anthropic)](https://www.anthropic.com/news/claude-sonnet-5) — 2026-06-30 · [Prompting Claude Sonnet 5 (Docs)](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-sonnet-5).

## 4. Fable 5 / 5.1

✅ **REAKTIVIERT (2026-07-07).** Die Suspendierung vom 2026-06-12 (Export-Control-Direktive, globale Abschaltung) ist aufgehoben — des Nutzers Zugang verifiziert: Setup-Audit-Session 2026-07-07 lief nachweislich auf `claude-fable-5` (via `/model fable`, 1M-Kontext-Window). Diese Sektion gilt wieder voll. Refusal-Handling siehe „Refusal-Kategorien + Fallback" unten.

**Fable 5.1 / Mythos 5.1 GA (2026-09-01, v4.22, jetzt Vorgänger).** Löst Fable 5 als aktuelles Ziel-Modell ab — Modell-ID `claude-fable-5-1`, verfügbar in Claude, Claude Code, Claude Platform, Cursor (Mythos 5.1 weiterhin nur vetted Cyber-/Life-Sciences-Programme statt Glasswing). Schlägt Opus 5 in allen von Anthropic veröffentlichten Benchmark-Kategorien, verdoppelt Fable 5 auf Business-Workflows, mehr als verdoppelt auf agentic Scientific Research. Cache-Reads −75 % (neu $0,25/MTok), Standard-Pricing unverändert $10/$50 pro MTok — typische Workload-Kosten ø −25 %, stark agentic bis −45 %. Default-Effort: **High in Claude Code, Medium in Claude Cowork**. Weniger False-Positives bei Safeguards (−60 % Cyber, −85 % elementare Bio) und bessere Selbstverifikation über lange Tasks. Die Hebel 1–5 unten (weniger prescriptive, async-Harness, Progress-Audit, Verifier-Subagents, Boundaries) sowie die Refusal-Kategorien gelten inhaltlich unverändert für 5.1 — nur Modell-ID und Kosten-/Performance-Zahlen sind neu. Quelle: [Introducing Claude Fable 5.1 and Claude Mythos 5.1](https://www.anthropic.com/claude-fable-and-mythos-5-1) — 2026-09-01.

| Aufgabe | Empfohlener Effort | Begründung |
|---------|---------------------|------------|
| Fable 5 / Mythos 5 — Standard | `high` (Default) | Primärer Intelligence/Latency/Cost-Hebel. `low`/`medium` auf Fable 5 performen oft ≥ `xhigh` auf Vorgängern → bei „läuft, aber zu langsam/zu gründlich" runterdrehen |
| Fable 5 / Mythos 5 — capability-sensitive (hardest unsolved problems) | `xhigh` | Höchste Verifikations- + Reasoning-Tiefe; Turns laufen Minuten–Stunden → async-Harness/Timeouts anpassen |

**Bio-Classifier neu getuned (2026-08-07) — alte Pauschal-Annahme ist überholt.** Anthropic hat die Constitution des Bio-Classifiers neu geschrieben und nachtrainiert: bio-bezogene Fallbacks −85 %, in **Claude Code −17 %** gesamt (claude.ai −67 %, Cowork −55 %, Platform −7 %). Benigne Klinik-/Bildungs-/Symptom-/Laborwert-Fragen fallen kaum noch zurück. Weiter zurückgeworfen werden **dual-use**-Themen — Virologie, Toxikologie, Molecular Design — sowie professionelle Bio-Forschung/Drug-Development. **Fallback-Ziel für die Bio-Kategorie ist Opus 5**, nicht Opus 4.8 („a capable model that does not have the same level of biological capability as Fable 5"). Quelle: [Improving Fable 5's biology safeguards](https://www.anthropic.com/news/improving-fable-5-s-biology-safeguards) — 2026-08-07.

## 5. Kompatibilitäts-Matrix der älteren Generationen

| Modell-Stand | Deprecated / Problematisch | Empfohlen |
|--------------|----------------------------|-----------|
| Claude 4.6+ | Prefill auf letztem Assistant-Turn (400-Error) | System-Prompt-Anweisung für Output-Format |
| Claude 4.7 (high/xhigh effort) | „Denk Schritt für Schritt"-Scaffolding | Effort-Level statt Scaffolding |
| Claude 4.7 | Implizite Anweisungs-Generalisierung | Scope explizit pro Item |
| Claude 4.5+ | „MUST"/„CRITICAL"-Kraftausdrücke | Normale Imperative |
| Claude < 4.7 | `budget_tokens` für Extended Thinking | `thinking: adaptive` + `effort: high/xhigh` |
| Claude 4.7 | `temperature` / `top_p` / `top_k` setzen | Parameter weglassen, Verhalten per Prompt steuern |
| Claude 4.7 | Thinking-Display omitted by default (leere `thinking`-Blocks) | `thinking: {type: "adaptive", display: "summarized"}` für UI-Streaming-Sichtbarkeit |
| Claude 4.7 | Forced Status-Update- oder „double-check"-Scaffolding | Scaffolding entfernen; bei Bedarf konkretes Output-Beispiel statt Trigger-Regel |
| Claude 4.7 | Neuer Tokenizer 1.0×–1.35× Tokens vs 4.6 | `max_tokens` und Compaction-Trigger um ~30 % erhöhen |
| Claude Opus 4.8 (2026-05-28) | Explizites `effort: "high"` (redundant) | Default ist `high` auf allen Surfaces — nur abweichende Stufe (`xhigh`/`medium`/`low`) explizit setzen |
| Claude Opus 4.8 | Anti-Undertriggering-Scaffolding für Tool-Use | Tool-Triggering ab Werk besser — Scaffolding entfernen, re-baselinen |
| Claude Opus 4.8 | Prefill / voller System-Prompt-Restate für Kontext-Update in langen Loops | Mid-Conversation-System-Messages (`role:"system"` nach User-Turn, kein Beta-Header) — hält Prompt-Cache |
| Claude Opus 4.8 | (erbt 4.7-Constraints: Sampling-Params, Adaptive-only, `budget_tokens` → alle 400-Error) | unverändert — Code von 4.7 läuft ohne Änderung |
| Claude Opus 5 (GA 2026-07, `claude-opus-5`) | (erbt 4.8-Surface: Sampling-Params, Adaptive-only, `budget_tokens` → alle 400-Error) | unverändert — Code von 4.8 läuft ohne Änderung; neuer Default für komplexes agentic Coding/Enterprise, effort-Default `high` (API+CC); Coding/Agentic: Start `high`, `xhigh` nur bei anspruchsvoller Arbeit (die frühere Angabe „Start `xhigh`“ war ein Widerspruch zum Opus-5-Block und ist korrigiert) |
| Claude Opus 5 | Explizites `effort: "high"` (redundant auf API+CC) | Nur abweichende Stufe (`xhigh`/`medium`/`low`) explizit setzen; claude.ai-Default explizit |
| Claude Opus 5 | Verify-/Double-Check-/„re-verify"-Instruktionen + Verify-Subagents aus 4.x-Prompts → **Over-Verification** | Weglassen; stattdessen Scope-Constraint. Self-Check-Baustein nur noch für 4.x/Sonnet |
| Claude Opus 5 | „Spawn mehr Subagents"-Anweisungen (4.7/4.8-Logik) → Über-Delegation, multipliziert Kosten | Cappen: nur große, echt unabhängige Tracks; keine Verify-Subagents; deterministischer Spawn-Cap |
| Claude Opus 5 | Effort als Längen-Hebel nutzen (steuert nur Thinking-Volumen); Default-Antworten + Deliverables länger als 4.8 | Länge, Progress-Narration, Deliverable-Länge und Korrektur-Narration je einzeln explizit prompten (Positiv-Beispiele) |
| Claude Opus 5 | `thinking:{type:"disabled"}` bei Effort `xhigh`/`max` → **400-Error**; „denke nicht"-Regel im System-Prompt → XML-Tag-Leak + Tool-Calls-als-Text | Thinking anlassen, Kosten über Effort `low`/`medium` steuern; falls Disable zwingend: Effort ≤ `high` + kombinierte generische Instruktion, Tags nicht namentlich nennen |
| Claude Opus 5 | Thinking-Default AN (4.8: aus) → altes `max_tokens` deckt jetzt Thinking **+** Response | `max_tokens` neu kalibrieren, bei `xhigh`/`max` ab 64k |
| Claude Opus 5 | **Web-Fetch-Tool nicht verfügbar**; Priority Tier nicht unterstützt | Alternative für Web-Fetch einplanen; Modell-Routing entsprechend |
| Claude Opus 5 | Cyber-Refusals durch neue Safety-Classifier | `fallbacks: "default"` (Beta-Header `server-side-fallback-2026-07-01`) → kategorie-abhängiges Fallback-Modell (Doc-Beispiele: Opus 4.8) |
| Claude Opus 5 | Drip-Feed-Prompting aus 4.x (klein anfangen, über mehrere Turns nachschärfen) | Komplette Task-Spec vorab — Ziel, Constraints, Akzeptanz-Kriterium, Scope-Grenze in **einen** Prompt, dann laufen lassen; Opus 5 liefert fertige Tasks statt Stubs |
| Claude Opus 5 / Sonnet 5 (ganze Claude-5-Gen) | Über-prescriptive, dichte Regel-Enumerationen + redundante Instruktionen (Überconstraining) | Knappe Intent-Anweisungen, eine autoritative Instruktion, Progressive Disclosure (Detail in aktivierbare Skills) |
| Claude Fable 5 / Mythos 5 (GA 2026-06-09) | „Show-your-reasoning als Response-Text"-Instruktionen → `reasoning_extraction`-Refusal | Strukturierte `thinking`-Blöcke lesen + send-to-user-Tool; Refusal-Fallback per `fallbacks: "default"` oder eigener Liste (ein festes Ziel Opus 4.8 nennt die Doku nicht, geprüft 2026-11-13) |
| Claude Fable 5 / Mythos 5 | Über-prescriptive Skills/Prompts (lange Muster-Enumeration) degradieren Output | Kurze Intent-Instruktion statt Einzelregel-Enumeration (siehe `modelle_claude.md` Abschnitt 6, Long-Run-Hebel) |
| Claude Fable 5.2 / Mythos 5.2 (GA 2026-11-09) | „Antworte direkt ohne zu überlegen"-Zeilen (wirkten auf 5.1); „treat that answer as done"-Zeilen aus Opus-5.5-Prompts ungeprüft übernommen; „never"-Regeln ohne Geltungsbereich; von 5.1/Opus 5.5 übernommener Effort | Effort-Sweep ab `high`; Denkverbot streichen und Effort senken; Done-Zeilen nur behalten, wo Selbstkorrektur unerwünscht ist; Regeln mit Scope + Grund (`modelle_claude.md` Abschnitt 6, Fable-5.2-Prompting-Hebel) |
| Claude Fable 5 / Mythos 5 | Blockierender Harness + kurze Client-Timeouts | Turns laufen Minuten–Stunden → async-Harness, Streaming, Timeouts erhöhen; Progress-Claims gegen Tool-Results auditieren |
| Claude Fable 5 / Mythos 5 / Opus 5 | Offensive-Cyber-Prompts (auch benigne Security-Arbeit triggert) sowie `frontier_llm` (ML-/Modellbau-nahe Arbeit) und `general_harms` | `stop_reason: "refusal"` einplanen (normale Response, kein Error) → `fallbacks: "default"` + `server-side-fallback-2026-07-01`; auf `stop_reason` branchen, `stop_details.category` kann `null` sein. Mythos 5 nur Project-Glasswing |
| Claude Fable 5 | Pauschal-Annahme „jede Bio-Frage fällt zurück" (Stand vor 2026-08-07) | Classifier neu getuned: Bio-Fallbacks −85 % (CC gesamt −17 %) — benigne Klinik/Bildung/Symptome/Laborwerte laufen durch. Zurückgeworfen bleiben dual-use (Virologie, Toxikologie, Molecular Design) + professionelle Forschung/Drug-Dev; **Bio-Fallback-Ziel = Opus 5** |
| Claude Sonnet 4.5 (`claude-sonnet-4-5-20250929`) | **Deprecated 2026-09-30, Retirement 2026-11-30** | `claude-sonnet-5-5` (offizielles Ersatz-Mapping) |
| Claude Opus 4.5 (`claude-opus-4-5-20251101`, Alias `claude-opus-4-5`) (v4.31) | **Deprecated 2026-11-23, Retirement 2027-01-22** | `claude-opus-5-5` (offizielles Ersatz-Mapping). Quelle: [Model deprecations](https://platform.claude.com/docs/en/about-claude/model-deprecations), Abruf 2026-11-24 |
| Claude Opus 4.8 mit `speed: "fast"` (v4.28) | **Fast Mode deprecated 2026-10-30, Removal 2026-11-30**; Modell bleibt aktiv | `claude-opus-5-5` mit `speed: "fast"` |
| Claude Haiku 4.5 (`claude-haiku-4-5-20251001`) | Sperre „not sooner than **2026-10-15**" ist abgelaufen; Stand 2026-11-24 weiter **Active**, keine Deprecation angekündigt (v4.26, bestätigt v4.29, v4.31). Anthropic sagt ≥ 60 Tage Vorlauf zu | Neue Prompts auf `claude-haiku-5-5`; bestehende 4.5-Nutzung beobachten, Retirement frühestens 60 Tage nach einer Ankündigung |

## 6. Codex/GPT-Verlauf (Pins und Modellstände bis 2026-12-01)

  - **Drei Stufen (v4.20, verifiziert 2026-08-25):** `gpt-5.6-sol` = Flaggschiff (komplexes Coding, Computer-Use, Research, Cybersecurity — für mehrdeutige/harte/teure Tasks), `gpt-5.6-terra` = Alltags-Workhorse auf GPT-5.5-Niveau bei geringeren Kosten, `gpt-5.6-luna` = schnell/billig für hochvolumige Tasks mit klarem Erfolgskriterium. **CLI-Default ist `sol`**; des Nutzers `~/.codex/config.toml` pinnte auf **netcup vom 2026-08-25 bis 2026-12-01 ebenfalls `sol`** (der Nutzer-Entscheid „immer sol", Read-Then-Verify 2026-08-31 an der realen `config.toml`; am 01.12. durch „immer automatisch neuere“ ersetzt) — die frühere Aussage „beide Maschinen auf terra" ist auf netcup überholt. **PC-Seite unbelegt**: Stand 2026-08-25 lief sie noch auf `terra` mit des Nutzers Absicht, auf `sol` zu wechseln; `~/.codex` synct nicht, das muss pro Maschine separat verifiziert werden.
  - **Neuer Flaggschiff-Kandidat oberhalb `sol` (v4.22, 2026-09-07): `gpt-6-astra`** (GA-Ankündigung 2026-09-03, Modell-ID `gpt-6-astra`, gleiche Effort-Skala `low/medium/high/xhigh/max`). Rollout läuft **gestaffelt über ein Trusted-Access-Programm** — Pro/Enterprise/Business-Premium zuerst, Plus (des Nutzers Tarif) laut OpenAI „a few days" nach dem 2026-09-03-Start. **Konfidenz MITTEL**: Existenz + Specs sind primärquellen-belegt (`developers.openai.com/api/docs/models/gpt-6-astra`, Codex-CLI-PR #42605 seit v0.153.1), ob des Nutzers Plus-Zugang zum Prüfzeitpunkt (2026-09-07) schon freigeschaltet ist, ist **unbelegt** — vor Empfehlung mit `codex doctor` bzw. Modell-Picker gegenprüfen. des Nutzers damaliger Pin `sol` (Entscheid 2026-08-25) ist seit 2026-12-01 aufgehoben.
  - **Neu: `gpt-6.1-terra` (v4.27, API-Release 2026-10-26).** Laut [API Changelog](https://developers.openai.com/api/docs/changelog) und [Model guidance](https://developers.openai.com/api/docs/guides/latest-model) „a fast, efficient model for visual reasoning, precise computer use, and clear, natural writing"; Nachfolger von `gpt-5.6-terra`. **Effort `none/low/medium/high/xhigh/max`, Default `medium`** — anders als Astra und 6.1 Sol kennt Terra `none`. Migration laut Doc: gegen 5.6 Terra mit **gleichem** Effort vergleichen, Tool-Calls über die Responses API, `temperature`/`top_p`/`top_logprobs` bei Effort ≠ `none` entfernen. Eigene Prompting-Hinweise für Terra gibt es nicht; die GPT-6-Prompts (Astra-Abschnitt) gelten als Startpunkt. Die ChatGPT-/Codex-Modellseite führt „6.1 Terra" bereits unter den empfohlenen Modellen (Abruf 2026-10-27). **Preis $1/$5 pro MTok, Cached Input $0,05**, Fenster 1,05M, Output 128k, Cutoff 2026-06-01 ([Modellseite](https://developers.openai.com/api/docs/models/gpt-6.1-terra), Abruf 2026-11-02, v4.28). Die ID steht in `codex debug models` der CLI 0.159.0, nicht in der von 0.144.4 (Stand 2026-11-02; Kontext siehe Binary-Hinweis unten). Für `gpt-5.6-terra` nennt der Codex-Katalog seit 01.12. den Stichtag 2026-12-23 (siehe Pin-Bullet oben).
  - **GPT-6-Familie ist auf der ChatGPT-/Codex-Seite angekommen (v4.23, verifiziert 2026-09-29 an `learn.chatgpt.com/docs/models`).** Die Modell-Liste führt dort jetzt drei Stufen: `gpt-6-astra` (Flaggschiff, „most capable model for complex work across code, apps, and research"), `gpt-6-sol` (komplexes Coding + agentic Workflows, stärkere faktische Verlässlichkeit), `gpt-6-luna` (effizient, hohes Volumen). Als Vorgänger-Generation stehen `gpt-5.5`, `gpt-5.4`, `gpt-5.4-mini`. **des Nutzers Pin ist nicht betroffen** — die Seite sagt ausdrücklich „GPT-5.6 Sol, GPT-5.6 Terra, and GPT-5.6 Luna remain available during the rollout", ein Stichtag für 5.6 ist nirgends genannt. **Der Stichtag, der zählt: `gpt-5.5` verliert ChatGPT, ChatGPT Work und Codex am 2026-10-14** (API bleibt) — taucht eine 5.5-ID in einer Vorgabe auf, ersetzen und den Grund nennen. Seit **Codex-CLI 0.161.0** (Release 2026-10-07) ist `gpt-6.1-sol` der Default im gebündelten Katalog (v4.26, Quelle: [Release rust-v0.161.0](https://github.com/openai/codex/releases/tag/rust-v0.161.0)) — eine Maschine **ohne** Pin und mit aktueller CLI läuft also auf 6.1 Sol, eine ältere CLI auf ihrem eigenen Katalog-Default → maßgeblich sind `codex debug models` der genutzten CLI und der Banner (seit 2026-12-01 kein Pin mehr). netcup-Stand, Read-Then-Verify 2026-09-29: `model = "gpt-5.6-sol"`, `model_reasoning_effort = "medium"`, CLI 0.144.4 (0.159.0 verfügbar). **Binary-Hinweis (v4.28, Read-Then-Verify 2026-11-02): auf netcup liegen zwei CLIs.** `~/.local/bin/codex` ist 0.159.0 (Login-Shell), `/usr/bin/codex` ist 0.144.4 und läuft überall, wo `~/.local/bin` nicht im PATH steht, belegt in diesem Cron-Lauf. Die Versionsangaben früherer Checks hingen also am PATH: 0.144.4 und 0.159.0 sind kein Update-Verlauf. `codex_call.py` nimmt `shutil.which("codex")`, erbt also dieselbe Abhängigkeit. Laut `codex debug models` kennt 0.144.4 nur die 5.6-Familie, 0.159.0 auch die GPT-6-Modelle. Ein Pin auf ein GPT-6-Modell setzt deshalb voraus, dass beide Binaries aktuell sind oder das alte entfernt ist. Verfügbar ist 0.172.0 (`codex doctor`, 2026-11-24). Seit 2026-12-01 nimmt `codex_call.py` bevorzugt `~/.local/bin/codex`, auch im Cron.
  - **Neu: `gpt-6.1-sol` (v4.24, Release 2026-09-29 auf der DevDay).** Laut [Model guidance](https://developers.openai.com/api/docs/guides/latest-model) das aktuellste Modell — „near-Astra performance at a lower cost" für komplexes Coding, Computer Use und professionelle Arbeit; API $2/$10 pro MTok, Cached Input $0,10. In ChatGPT Work + Codex für Plus/Pro/Business/Enterprise/Edu, laut [learn.chatgpt.com/docs/models](https://learn.chatgpt.com/docs/models) neben `gpt-6-astra`/`gpt-6-luna` „recommended". **Effort-Skala `low/medium/high/xhigh/max`, Default `medium`, kein `none`/`minimal`** — wer von 5.6 Sol mit `none` kommt, muss auf `low` gehen. Tool-Calling mit Reasoning nur über die Responses API. **Kein Stichtag für 5.6 Sol** (der netcup-Pin darauf ist seit 2026-12-01 aufgehoben). Die ID kennt auf netcup nur die CLI 0.159.0, nicht 0.144.4 (`codex debug models`, 2026-11-02, siehe Binary-Hinweis); vor einem Pin-Wechsel beide Binaries klären. Quelle: [API Changelog](https://developers.openai.com/api/docs/changelog) — 2026-09-29.
  - **Retirement eingetreten (v4.21, 2026-08-31):** `gpt-5.4` und `gpt-5.4-mini` haben an diesem Tag den Codex-Zugang über ChatGPT-Login verloren (mit eigenem API-Key bleiben sie erreichbar — das wäre aber eine **getrennte Abrechnung ausserhalb des Plus-Abos**, und die Chat-App deckt ein Key nicht ab). Offizielles Mapping laut aktueller Modell-Seite (Stand 2026-10-19, v4.26): `gpt-5.4` → `gpt-6-sol`, `gpt-5.4-mini` → `gpt-6-luna` (das ursprüngliche Mapping vom 31.08. war `terra`/`luna`). des Nutzers netcup-Config war davon nicht betroffen (pinnte damals `sol`, nie `5.4`). Taucht eine 5.4-ID in einer Vorgabe auf: ersetzen und den Grund nennen.
