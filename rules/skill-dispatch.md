# Skill-Dispatch bei Namens-/Trigger-Kollisionen (Global Rule)

> Seit 2026-07-21: CLI-Builtins (`review`, `code-review`, `security-review`, `loop`, `deep-research`) sind nicht deaktivierbar; die Tabelle macht den Dispatch eindeutig.

## Dispatch-Tabelle: Intent → kanonischer Skill

| Intent | Kanonisch | NICHT nehmen |
|---|---|---|
| „review", „code review", Session-/PR-Review | **des Nutzers `review`-Skill** (Selbstlern-Schleife: findings.json, Outcome-Ledger, Phase-0-Recall) | Builtin `code-review`/`security-review`, Plugin-Reviewer |
| Schneller Einzel-File-/Diff-Check | `quick-review` | Builtin |
| „komplettes Projekt untersuchen" (Code **+** Architektur/Doku/Config/Hygiene/Betrieb/Ziel) | **`/review projekt`** (Achsen A-D + E-J, ab review v4.5) | `full-audit` (deckt nur die Code-Ebene ab) |
| Quartals-/Pre-Release-Audit als 5-Agent-Schwarm | `full-audit` (faehrt Phase 4.6 aus `/review` mit) | — |
| „security audit" (Code/Repo/Diff, SAST) | `security-audit` | `cso` |
| Infrastruktur-/Setup-Security, wiederkehrend, Trend | `cso` | `security-audit` |
| Debugging / „warum kaputt" | `investigate` | — |
| Plan oder großen Auftrag streng kritisieren, Pre-Mortem, „zerreiß den Plan" | `lyra` (Modus Kritik, ab v6.0.0) | `plan-ceo-review` (Scope/Ambition), `council` (offene Entscheidung), `gate` (Abnahme fertiger Änderungen) |
| Schnelle Multi-Search inline, Datei-Report | `websuche` | — |
| Tiefer adversarial verifizierter Zitat-Report | Builtin `deep-research` | — |
| Recherche als delegierter Subagent | `web-researcher`-Agent | — |
| Neuen Skill bauen | `skill-create` | skill-creator-Plugin |
| Recurring-Intervall-Task in DIESER Session | Builtin `loop` | `loopmode` |
| Autonome Bot-Operator-Schleife (Games) | `loopmode` | Builtin `loop` |
| UI-/Seiten-Design, Seite oder Dashboard bauen (Mockups, Varianten, HTML) | (Stufe V: `site-anatomy` für das Vorbild) → `design-shotgun` optional → `design-html` → Tor (`rules/design-qualitaet.md`). Stilquelle: `frontend-design`, `impeccable`, Anti-KI-Checkliste | `design-taste-frontend` als alleinige Stilquelle; Builtin `/design` (Research-Preview, `disable-model-invocation` — nur der Nutzer kann es tippen; Probe 2026-09-29) |
| Eigene Oberfläche oder Animation prüfen | `visual_sheet.mjs --pruefen`, beide Checklisten (`anti_ki_checkliste.md`, `visual_sheet_checkliste.md`), Zweitblick; Tiefenstufe `impeccable` critique | `ui-critique` allein (nur Code) |
| Fremde Website (URL/Domain) gestalterisch analysieren oder als Vorlage fürs eigene Design nutzen | `site-anatomy` (danach `design-html` über DESIGN.md + Sektionsplan) | `leanrea` (nur Technik: Bundles, APIs), `impeccable` extract/critique, `ui-critique` (nur eigener Code), `design:design-critique` |
| Bewegung einer fremden Seite zerlegen | `site-anatomy` (Phase 2d „Bewegung“); JS-Zeitleisten → `leanrea` | Screenshots allein |
| Perspektive zu einer Urteils-Frage im Review | **läuft automatisch** (review K6, Trigger C1–C5, Einzel-Mitglied ~1,5k) | nicht zusätzlich `/council` starten |
| Echte Deliberation zu einer offenen Entscheidung | `/council --duo --no-auto-route` bzw. `--triad --no-auto-route` (~21–23k, nur Claude-Mitglieder) | `--full` (~47k) außer der Nutzer will es ausdrücklich; ohne `--no-auto-route` routet council 1.2.0 Mitglieder automatisch an Codex/Gemini (Prompts an OpenAI/Google, an `codex_call.py`/`gemini_call.py` vorbei, SkillSpector-Fund 21.11.2026) – nur auf des Nutzers ausdrücklichen Wunsch |

## Regel
1. Bei Namens-Gleichheit gewinnt **des Nutzers eigener Skill** (getunte Pipeline) über Builtin/Plugin — außer die Tabelle sagt explizit anders.
2. Nie zwei überlappende Skills für denselben Intent in einem Turn laden.

## Plugin-Zustand

Pro Maschine verschieden (`enabledPlugins` in `settings.json` synct nicht). Vor jeder Aussage darüber auf der
betreffenden Maschine an `settings.json` belegen, nicht aus Erinnerung. Stand und Gründe: wz
`setup/plugin-inventar-ist-pro-maschine-seit-pc-plugins-5c19` und `setup/plugin-abschaltungen-gruende-je-plugin-und-cowork-8539`.
Die Dispatch-Regeln oben gelten unabhängig davon.
