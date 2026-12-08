<!-- bestand-ok: opus 4 -->
# Lyra — Claude-Code-Hebel für optimierte Prompts

Nachschlagewerk, wenn der optimierte Prompt in Claude Code läuft (interaktiv, `claude -p`, Routinen,
Subagents). Die Kurzregeln stehen in `SKILL.md` Phase 3.

## Inhalt

1. Long-Run: `/goal`, Hintergrundjobs, Wiederkehrendes
2. Native UI-Kommandos
3. Output-Styles
4. Subagents: Delegation, Caps, Fork
5. Multi-Agent-Orchestrierung
6. Dynamic Workflows und Ultracode
7. Fast Mode
8. Effort-Schlüsselwort `ultrathink`
9. Skill-Aufrufe im Prompt: Namen und unbeaufsichtigte Läufe
10. Active Monitoring per Hook

## 1. Long-Run: `/goal`, Hintergrundjobs, Wiederkehrendes

**Ausgangslage (Stand 2026-12-08).** des Nutzers Plan hat nur noch ein Wochenlimit (der Nutzer, November 2026). Der frühere
Skill `wakeup-setup` (Wake-Up nach Limit-Reset, PROGRESS-Pflicht) ist seit 2026-12-06 archiviert (MB500,
`~/.claude/_archive/skills_2026-12-06/`). Lyra nennt ihn nicht mehr. An seine Stelle treten vier native Wege und eine
Regel:

| Bedarf | Weg | Wie Lyra es in den Output schreibt |
|---|---|---|
| Arbeiten, bis eine Bedingung erfüllt ist | `/goal <messbare Bedingung>` | Voraussetzungs-Zeile am Prompt-Anfang |
| Langer Befehl (Build, Test-Suite, Lauf eines Skripts) innerhalb einer Session | Bash mit `run_in_background` oder das Werkzeug `Monitor` (beide melden ihr Ende und wecken die Session) | Anweisung im Prompt: „Lange Jobs mit run_in_background oder Monitor starten“ |
| Wiederholung im Intervall | `/loop` | Voraussetzungs-Zeile |
| Zeitgesteuert, unabhängig von einer offenen Session | `/schedule` (Cloud) bzw. des Nutzers Server-Routinen (Cron + `routine_wrap.sh`) | Hinweis im Output |

**Nie `nohup … &`:** Ein so gestarteter Prozess meldet sein Ende nicht; die Session bekommt keinen neuen Zug und
schläft, bis jemand schreibt. **Regel „Nicht ankündigen, machen“** (`~/.claude/rules/session-disziplin.md`,
„Dranbleiben“ Punkt 4, der Nutzer 2026-12-05): Eine Session arbeitet nur innerhalb eines Zugs. Ein Zugende mit „ich werte
jetzt aus“ ohne Werkzeugaufruf weckt nichts mehr; der Stop-Hook `ankuendigung_ohne_tat.py` blockt so ein Zugende einmal.
Für optimierte Prompts an Claude-Code-Sessions heißt das: Arbeit im selben Zug starten, lange Jobs nur mit
Benachrichtigung. Das deckt sich mit den Modell-Hebeln gegen zu frühes Stoppen (`modelle_claude.md` Abschnitte 3 und 6).

**Usage-Limit.** Interaktive Sessions können auf den Reset eines Usage-Limits warten und danach selbst weitermachen
(Setting `autoContinueAtUsageLimit`); ein aktives Goal pausiert dann und läuft nach dem Reset weiter. In
`claude -p`, Hintergrund- und Remote-Control-Sessions pausieren Workflows nicht, dort scheitert der betroffene Agent.
Quellen: [Goal](https://code.claude.com/docs/en/goal) · [Workflows](https://code.claude.com/docs/en/workflows) —
Abruf 2026-12-08 (die Seite zum Setting selbst nicht gelesen).

**`/goal` im Detail** ([Keep Claude working toward a goal](https://code.claude.com/docs/en/goal), Abruf 2026-12-08):

- Ein Slash-Befehl, den der Nutzer tippt; eine Session kann ihn nicht über das Skill-Tool auslösen
  (`Skill(goal)` meldete am 2026-08-14 „goal is a UI command“). In `claude -p "/goal …"` läuft die Schleife bis zum
  Ende in einem Aufruf; `--output-format stream-json --verbose` zeigt den Fortschritt.
- Nach jedem Turn prüft ein kleines schnelles Modell die Bedingung. Es „doesn't run commands or read files
  independently“ und urteilt nur über das Transkript. Messbar heißt deshalb: durch Claudes eigene Ausgabe belegbar
  („`npm test` exits 0“, „`git status` ist clean“), nicht „die Datenbank ist konsistent“.
- Eine Bedingung enthält einen messbaren End-State, den genannten Nachweis und die Constraints unterwegs, höchstens
  4.000 Zeichen. Laufzeit begrenzt man in der Bedingung selbst („… oder stoppe nach 20 Turns“).
- Läuft ein Subagent oder ein Hintergrundbefehl, wird der Turn nicht bewertet; nach 30 min kommt ein Check-in, danach
  mit Backoff (1 h, dann alle 2 h). `CLAUDE_CODE_GOAL_CHECKIN_MINUTES=0` schaltet Check-ins und automatische Retries ab.
- Das Goal **löscht sich** bei Fehlern, die der Nutzer beheben muss: Auth-Fehler (wenn Claude Code die Zugangsdaten selbst
  verwaltet), volle Platte beim Login-Erneuern, leeres Guthaben, nicht auflösbarer Context-Overflow, nicht verfügbares
  Modell. **Überlast und Verbindungsabbrüche** retryt es (höchstens dreimal), **Rate- und Usage-Limits pausieren** das
  Goal (interaktiv ab Claude Code 2.1.269). Die frühere Aussage „Rate-Limits laufen weiter“ (Abruf 2026-08-25) ist damit
  überholt.
- `/goal` ändert den Permission-Mode nicht: unbeaufsichtigt nur im Auto-Mode sinnvoll. Es braucht aktivierte Hooks
  und einen getrusteten Ordner. `/goal clear` beendet es.

Mapping-Wahl: `/goal` = eine Bedingung · `/loop` = Intervall · `/schedule` = Zeitplan in der Cloud · Hintergrundjob
mit Benachrichtigung = ein langer Befehl in der laufenden Session. Nur bei eindeutigem Mapping referenzieren.

## 2. Native UI-Kommandos

**Weitere native UI-Kommandos als Empfehlungs-Kandidaten** (Situationsliste: `~/.claude/rules/native-skills-erkennung.md`, voller Katalog: `~/.claude/templates/native_kommandos_katalog.md`, Quelle code.claude.com/docs/en/commands): `/background` (Long-Run löst sich vom Terminal), `/subtask` (Nebenauftrag als **Fork** — erbt die bisherige Konversation samt Prompt-Cache, nur das Ergebnis kommt zurück; Hauptkontext bleibt sauber, siehe „Fork ≠ frischer Subagent"), `/fork`/`/branch` (Varianten explorieren), `/autocompact <tokens>` (Kontext-Schwelle, Anschluss an Loopmode-Stufenregel), `/effort`/`/fast` (Kosten-Qualitäts-Regler), `/batch` (paralleler Groß-Refactor), `/autofix-pr` (PR-Wächter). Gleiche Regel wie bei `/goal`: als Voraussetzungs-/Empfehlungs-Zeile an den Prompt-Anfang, nie als Logik in den Prompt hineinbauen.

## 3. Output-Styles

**Output-Style statt Prompt-Text (v4.19, nur Ziel-Umgebung Claude Code):** Seit v2.1.237 gibt es **`Concise`** als eingebauten Output-Style — „leads with the result, skips preamble and narration, and keeps responses short by default, while doing the engineering work as thoroughly as in the Default style". Er sitzt im **System-Prompt** (`"outputStyle": "Concise"` in einer settings-Datei oder `/config` → *Output style*) und deckt damit die Längen-Hebel 1 und 2 (`modelle_claude.md` Abschnitt 9) für die ganze Session ab, statt sie in jeden Prompt zu kopieren. Vollständig bleiben Fehler-Reports, Sicherheits-Warnungen und Bestätigungen destruktiver Aktionen; auf Nachfrage antwortet Claude weiter ausführlich. Zweiter Stil mit Prompt-Wirkung: **`Proactive`** (handelt sofort, trifft Routine-Annahmen selbst — stärker als Auto-Mode, ändert den Permission-Mode aber nicht).

Drei Einschränkungen, die den Prompt-Hebel **nicht** ersetzbar machen:

- Ein Style-Wechsel greift erst nach `/clear` oder in einer neuen Session (Output-Style ist Teil des einmalig gelesenen System-Prompts).
- Output-Styles gelten nur für die Hauptkonversation — **Subagents laufen mit eigenem System-Prompt**, einzige Ausnahme ist der Fork, der den Parent-System-Prompt erbt. Für Subagent-lastige Prompts bleibt die explizite Längen-Instruktion nötig.
- Hebel 3 (Deliverable-Länge) und 4 (Korrektur-Narration) deckt `Concise` nicht ab — die bleiben Prompt-Sache.

Bei API-Ziel gibt es keine Output-Styles → dort greifen ausschließlich die vier Prompt-Hebel. Konsequenz für Lyras Output: bei CLI-Ziel den Style als **Voraussetzungs-Zeile** empfehlen (gleiches Muster wie `/goal`), nicht als Prompt-Inhalt. Quelle: [Output styles](https://code.claude.com/docs/en/output-styles) · [Week 34](https://code.claude.com/docs/en/whats-new/2026-w34) — 2026-08-17–21.

## 4. Subagents: Delegation, Caps, Fork

**Subagent-Spawning explizit steuern (v4.15):** Die 4.x-Modelle mussten zum Delegieren ermuntert werden (`alte_muster.md`). *Opus 5 und 5.5* delegieren **von sich aus mehr** → **cappen** (Delegation multipliziert Kosten + Zeit bei kleinen Tasks). Bausteine im Prompt:

> „Delegiere nur bei großen, echt unabhängigen und parallelisierbaren Tracks (z.B. breite Multi-File-Untersuchung). Delegiere nichts, was du selbst in einer Handvoll Tool-Calls erledigst, und nutze **keine** Subagents zum Verifizieren/Doppel-Prüfen deiner eigenen Arbeit. Reicht ein Subagent, nimm einen statt mehrerer — Spawn-Counts niedrig halten."

Zusätzlich einen **deterministischen Cap** setzen statt nur zu prompten — in Claude Code und im Agent SDK sind das (v4.19, Namen aus der Opus-5-Doc, ab Claude Code 2.1.217):

| Hebel | Wirkung |
|---|---|
| `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` | wie tief Subagents weitere Subagents starten dürfen |
| `CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS` | wie viele gleichzeitig laufen |
| SDK-Option `max_budget_usd` | harter Spend-Deckel statt Stück-Zahl |
| Agent-Tool-Parameter `effort` (Claude Code ab **2.1.292**, v4.25) | Effort **pro Subagent-Aufruf** setzen statt den Session-Level zu erben — Fan-out-Worker auf `low`/`medium`, nur der Synthese-Schritt auf dem hohen Level. Seit 2.1.296 zusätzlich `CLAUDE_CODE_WORKFLOW_SUBAGENT_MODEL` (ein Modell für alle Workflow-Agents). Quelle: [CHANGELOG](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md) |
| `CLAUDE_CODE_SUBAGENT_EFFORT` (Claude Code ab **2.1.316**, v4.28) | Effort für Subagents, wenn nichts anderes einen nennt; der Agent-Tool-Parameter ist der Einzelfall-Hebel. Sinnvoll als Voraussetzungs-Zeile bei Fan-out-Prompts. Quelle: [CHANGELOG](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md) |
| Modellwechsel im Subagent (Claude Code ab **2.1.317**, v4.29) | Subagents und Teammates auf einem **anderen Modell** nehmen dessen gespeicherten bzw. Default-Effort, nicht den der Session. Wer einen Worker auf Haiku 5.5 oder Sonnet 5.5 schickt und eine bestimmte Stufe braucht, setzt `effort` im Agent-Aufruf ausdrücklich. Quelle: [CHANGELOG](https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md) (2.1.317, Abruf 2026-11-09) |

**Wichtig für des Nutzers headless-/SDK-Läufe:** Claude Code fügt seine eigene Delegations-Instruktion auf Opus 5 (für 5.5 nicht einzeln geprüft) **nur beim `claude_code`-System-Prompt-Preset** hinzu. Bei custom oder weggelassenem System-Prompt (Agent SDK, `--append-system-prompt`-Konstruktionen) fehlt sie — dann gehört der Cap-Baustein oben explizit in den Prompt. Positiv: Opus 5 koordiniert Subagent-Teams gut (Writer-Verifier-Muster, kaum gegenseitiges Überschreiben) — der Hebel ist Kosten, nicht Qualität.

*Harness-Stand 2026-08-11:* Claude Code hat den **200-Subagent-pro-Session-Cap entfernt** (Week 32) — Concurrency- und Tiefen-Limits bleiben. Die Cap-Empfehlung oben ist damit **rein Kosten-/Zeit-begründet**, nicht mehr „der Harness verweigert sonst".

**Fork ≠ frischer Subagent (v4.19, Claude Code ab v2.1.232):** Fork-Mode ist in interaktiven Sessions **per Default an** — seit **v2.1.302** auch in `claude -p`, im Agent SDK, in der Desktop-App und in VS Code (v4.26; vorher in `-p`/SDK aus). `CLAUDE_CODE_FORK_SUBAGENT=0` schaltet ab. Ebenfalls 2.1.302: Agent-Calls *innerhalb* von Subagents laufen per Default im Vordergrund. Für des Nutzers headless-Routinen heißt das: ein delegierter Nebenauftrag erbt jetzt den ganzen Kontext samt Cache, statt frisch zu starten. Ein Fork „inherits the entire conversation so far instead of starting fresh" — gleicher System-Prompt, gleiche Tools, gleiches Modell, **geteilter Prompt-Cache**; nur das Endergebnis kommt in den Hauptkontext zurück. Manueller Trigger: `/subtask <auftrag>`. Ebenfalls seit v2.1.232: von Claude gestartete Subagents laufen in interaktiven Sessions **im Hintergrund**.

Konsequenz für die Cap-Regel: gecappt wird das **frische** Fan-out (jeder frische Subagent baut Kontext neu auf und zahlt ihn voll). Eine Seitenaufgabe, die den bisherigen Gesprächskontext braucht, ist als **Fork billiger als eine Neu-Erklärung** — dort ist „delegiere nicht" das teurere Ergebnis. Im Prompt entsprechend unterscheiden statt pauschal zu cappen. Quelle: [Sub-agents §Fork](https://code.claude.com/docs/en/sub-agents) · [Week 33](https://code.claude.com/docs/en/whats-new/2026-w33) — 2026-08-10–14.

## 5. Multi-Agent-Orchestrierung

**Multi-Agent-Orchestration-Routing** (bei echter Parallelisierbarkeit von Sub-Tasks): Coordinator-Prompt **nur** für Orchestrierungs-Entscheidungen schreiben (welcher Subagent, wie Resultate mergen) — Worker-Prompts bleiben unverändert. Cost-Pattern: günstiges Routing-Modell (seit 2026-10-07 **Haiku 5.5**, `claude-haiku-5-5`, Effort `low`/`medium` — gebaut für Klassifikation/Routing/Subagent-Tasks) als Coordinator, teures Modell (Opus 5.5 / Sonnet 5.5) als Worker für Quality-kritische Sub-Tasks. **Anti-Pattern**: Multi-Agent ohne echte Parallelisierbarkeit — Coordination-Overhead frisst den Speed-Gain, Debugging wird schwerer.

*Drittes Muster — **Advisor** (Managed Agents, seit 2026-08-07):* ein mindestens gleich starkes Modell als `{"type":"advisor"}`-Eintrag im Multiagent-Roster, das der Primary-Thread **mid-turn für strategische Beratung** konsultiert. Umkehrung des Cost-Patterns oben (dort billiger Coordinator + teure Worker). Nur Managed Agents — für des Nutzers CLI-Workloads ist das Pendant der Cross-Model-Consult via `codex-bridge`.

## 6. Dynamic Workflows und Ultracode

Belegt am 2026-12-08 an [Orchestrate subagents at scale with dynamic workflows](https://code.claude.com/docs/en/workflows)
und [Model configuration](https://code.claude.com/docs/en/model-config) sowie an den Texten der installierten CLI
2.1.337 („Enable ultracode for the session: standing dynamic-workflow orchestration at any effort level“).

- **Dynamic Workflows:** Claude schreibt ein JavaScript-Skript, das viele Subagents orchestriert (`agent()`,
  `pipeline()`, `parallel()`); die Laufzeit führt es im Hintergrund aus, nur das Endergebnis kommt in den Kontext.
  Verfügbar auf allen bezahlten Plänen (auf Pro per `/config` einzuschalten), in CLI, Desktop, IDE, `claude -p` und
  Agent SDK. Grenzen: standardmäßig bis 16 Agents gleichzeitig, 1.000 `agent()`-Aufrufe je Lauf. Mitgeliefert ist
  `/deep-research`; gelungene Läufe lassen sich unter `/workflows` als eigener Befehl speichern.
- **Ultracode ist eine Claude-Code-Einstellung, kein Effort-Level.** Mit ihr plant Claude für jede substanzielle
  Aufgabe der Session einen Workflow, auf dem Effort-Level, auf dem die Session gerade läuft. Einschalten mit
  `/effort ultracode` (Ausschalten `/effort ultracode off`), mit `claude --effort ultracode` (setzt zusätzlich `xhigh`)
  oder dauerhaft über das Setting `ultracode`. Vor Claude Code 2.1.284 setzte `/effort ultracode` die Session auf
  `xhigh`; Lyras frühere Beschreibung „Ultracode = `xhigh` + stehende Workflow-Permission“ (v4.10) ist damit überholt.
- **Einzelauftrag statt Session-Modus:** Das Wort `ultracode` in einem selbst getippten Prompt (oder „use a
  workflow“) lässt nur diesen Auftrag als Workflow laufen. Das Keyword wirkt **nicht** in `claude -p`, in Scheduled
  Tasks, in nicht als menschlich markierten SDK-Prompts und in weitergeleiteten Webhook-/PR-Texten. Ein optimierter
  Prompt für Routinen bittet deshalb ausdrücklich um einen Workflow und erlaubt das Werkzeug per Permission
  `Workflow` (bzw. `Workflow(<name>)`).
- **Nicht verfügbar**, wenn Workflows abgeschaltet sind oder das Modell kein `xhigh` kennt.
- **Kosten:** Mit Ultracode braucht jede Anfrage mehr Tokens und Zeit; auf dem Abo zehrt das am Wochenlimit. Die
  Warnung „Large workflow“ (über 25 Agents oder 1,5 Mio. Tokens) und das Limit gleichzeitiger Subagents entfallen,
  solange Ultracode an ist.

**Regel für Lyra:** Ultracode bzw. einen Workflow nur empfehlen, wenn der Auftrag echt parallelisierbar und größer
als eine Konversation ist (Codebase-Audit, Migration vieler Dateien, gegengeprüfte Recherche). Dann im Output als
Empfehlungs-Zeile („Als Workflow fahren: `ultracode` vor den Auftrag setzen“), nie als Logik im Prompt. Für Routine-
und Einzelaufgaben nicht, weil es Tokens und Wochenlimit kostet, ohne die Qualität zu heben.

## 7. Fast Mode

**Fast Mode** — zwei Oberflächen, **gleiches Opus, kein Modell-Downgrade**, nur schnellere Output-Tokens/s:
- **Claude Code:** Toggle `/fast` (oder Modellauswahl-Menü). Für des Nutzers CLI-Alltag der relevante Hebel. Trade-off auf dem Abo: kein $-Aufpreis, aber schnellerer Verbrauch des Wochenlimits (des Nutzers Plan hat seit November 2026 nur noch ein Wochenlimit).
- **Claude API:** `speed: "fast"`, bis 2.5× Tokens/s bei **Premium-Pricing**. **Auf Opus 5.5 seit 2026-10-15 aus der Research-Preview** (v4.26): kein Zugangs-Antrag, kein Beta-Header `fast-mode-2026-02-01` mehr nötig (mitgeschickt schadet er nicht), eigenes Default-Rate-Limit in den Tiers Start/Build/Scale; Preis laut Opus-5.5-Block $8/$40. Für Opus 5 bleibt es Research-Preview **mit** Header; Fast Mode auf Opus 4.8 ist seit 2026-11-30 entfernt (`alte_muster.md`). Fable 5.2: Fast Mode $16/$80 (siehe `ziel_modelle.md` Routing-Tabelle). Quelle: [Fast mode](https://platform.claude.com/docs/en/build-with-claude/fast-mode) · [Release Notes](https://platform.claude.com/docs/en/release-notes/overview) — 2026-10-30.

**Aktive Empfehlungs-Regel (Lyra sagt der Nutzer WANN):** Wenn der Task **latenz-sensitiv + output-lastig** ist — der Nutzer wartet interaktiv auf viel Text/Code, hohe Antwort-Menge, schnelle Iterations-Schleife (Draft→Feedback→Redraft), Bulk-Generierung — im Output notieren: „→ **Fast Mode erwägen** (`/fast`): identische Qualität, Antwort kommt schneller." **NICHT empfehlen** bei: Quality-kritischen Einzel-Tasks (Premium-Aufpreis/Quota-Burn ohne Gewinn), Nacht-/Autonom-/Long-Run-Läufen (Latenz irrelevant, `/fast` nur schnellerer Quota-Verbrauch), Reasoning-schweren Tasks (Effort schlägt Speed). Faustregel: **Fast Mode = Latenz-Hebel, Effort = Qualitäts-Hebel** — nie verwechseln, nie beide gegen dasselbe Problem werfen.

## 8. Effort-Schlüsselwort `ultrathink`

`ultrathink` irgendwo im Prompt fordert für diesen Turn tieferes Nachdenken an, ohne den Session-Effort zu ändern;
Claude Code fügt dafür eine Anweisung in den Kontext ein. Auf `xhigh` hebt das Wort den Turn nur, wenn es getippt wird:
im Terminal (ab Claude Code 2.1.311, das Wort erscheint dann in Regenbogenfarben), im VS-Code-Chat und in lokalen
Sessions im Code-Tab der Desktop-App (je ab 2.1.316). `CLAUDE_CODE_DISABLE_ULTRATHINK=1` schaltet das Keyword ab.
„think“, „think hard“ usw. sind keine Keywords. Ob `claude -p` das Wort auswertet, sagt die Doku nicht; dort den
Effort ausdrücklich setzen. Die CLI 2.1.337 behandelt `ultracode`, `ultraplan`, `ultrareview` und `ultrathink` als
Wörter, die „only the user may type“. Quelle: [Model configuration](https://code.claude.com/docs/en/model-config),
Abruf 2026-12-08.

## 9. Skill-Aufrufe im Prompt: Namen und unbeaufsichtigte Läufe

1. **Nur verifizierte Skill-Namen** — referenziere ausschließlich Skills/Hooks die in der aktuellen Session-Skill-Liste (system-reminder) ODER unter `~/.claude/skills/` / `~/.claude/hooks/` real existieren. Geratene Namen (`/code-check` o.ä.) sind verboten — analog „keine erfundenen Best Practices". Im Zweifel generisch formulieren („erwäge einen Review-Skill") statt konkreten Namen raten. **Namenskollision `/review` (Stand 2026-08-11, nicht neu geprüft):** Claude Code hat in Week 32 (v2.1.220–224) `/review` zum **Alias von `/code-review`** gemacht — der Builtin beansprucht damit beide Namen, die früher eindeutige Trennung „nativer `/code-review` NEBEN des Nutzers Custom-`/review`" (2026-05-22, CC 2.1.147) gilt nicht mehr. Beim Review-Mapping deshalb **benennen welcher gemeint ist** („des Nutzers `/review`-Skill (Selbstlern-Schleife, findings.json)" vs. „Builtin `/code-review`"), nie den nackten Namen. Kanonischer Dispatch: `~/.claude/rules/skill-dispatch.md` — des Nutzers Skill gewinnt bei Review-Intent. Nebenbei: `/code-review` ohne Effort-Angabe erbt den zuletzt getippten Level.

2. **Unbeaufsichtigte Läufe (v4.31, Claude Code 2.1.325/2.1.330):** Geplante Tasks und `/loop` fragen vor einem Skill nach, der `allowed-tools` oder Hooks deklariert (Lyra selbst tut das). Ruft ein optimierter Prompt für `/loop`/Scheduled Tasks so einen Skill auf, als Voraussetzungs-Zeile `Skill(<name>)` in `permissions.allow` nennen, sonst hängt der Lauf an einer Rückfrage. Seit 2.1.330 laufen `/loop` und wiederkehrende Scheduled Tasks bis zu 30 statt 7 Tage. Quelle: [CHANGELOG](https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md), Abruf 2026-11-24.

## 10. Active Monitoring per Hook

**Active-Monitoring via Hook** (statt passiver Self-Monitoring-Regel im Prompt-Text): Wenn ein Prompt das Modell auffordert, Zustand X zu überwachen — Context-Usage, Token-Budget, Tool-Call-Counter, Datums-Drift, Service-Health, Rate-Limit — läuft das im Flow oft ins Leere, weil das Modell nicht aktiv prüft. **Lösung:** Check in einen Lifecycle-Hook auslagern.

| Event | Typischer Use-Case |
|-------|--------------------|
| `UserPromptSubmit` | Context/Token-Usage-Schätzung pro der Nutzer-Eingabe |
| `PreToolUse` | Tool-Budget, destructive-Action-Guard, Pre-Condition-Check |
| `PostToolUse` | Side-Effect-Reminder, Test-Trigger nach Edit, Lint nach Write |
| `PreCompact` | State-Sicherung vor Compact (Backup der wichtigsten Files) |
| `Stop` | Session-Roll-Up, Notification, Status-Update |

Der Hook bekommt JSON via stdin (inkl. `transcript_path`, `session_id`, Event-spezifische Felder) und gibt `{"systemMessage": "..."}` zurück, das im nächsten Turn als injizierte System-Note sichtbar wird. Pattern:

```python
import json, sys
data = json.load(sys.stdin)
# Zustand aus transcript_path oder anderen Feldern messen
if condition:
    print(json.dumps({"systemMessage": "[FLAG] ..."}))
```

**Faustregel:** Passive Anweisung im SKILL.md/CLAUDE.md → wird im Flow vergessen. Active Hook → injiziert verlässlich. Bei Self-Monitoring-Tasks **immer** den Hook-Weg empfehlen.
