# Katalog der nativen Claude-Code-Kommandos (Referenz)

> Ausgelagert aus `~/.claude/rules/native-skills-erkennung.md` am 01.12.2026 (Regel-Audit Stufe 2, der Nutzer 07:47). Die Regel
> enthält nur die kompakte Liste „Situation → Kommando“; hier stehen Details und Grenzen. Quelle:
> code.claude.com/docs/en/commands, Stand 2026-08-14, Einzelwerte wie angegeben gegen das Binary geprüft
> (zuletzt 2.1.333 laut Regel-Audit: goal, subtask, background, btw, autofix-pr, batch, advisor, autocompact vorhanden).

Sessions sollen diese Kommandos **aktiv empfehlen**, wenn die Situation passt — der Nutzer kennt nicht jedes und erwartet den
Hinweis („dafür gibt es `/goal`, tipp es ein“). UI-Kommandos kann nur der Nutzer im Terminal auslösen.

| Situation | Empfehlen |
|---|---|
| Aufgabe soll laufen, bis eine Bedingung erfüllt ist („bis Tests grün", „bis deployed") | **`/goal <bedingung>`** — Claude arbeitet weiter bis erfüllt; `/goal clear` beendet |
| Langlauf soll Terminal nicht blockieren | **`/background`** (Session löst sich als Hintergrund-Agent) · `/fork [prompt]` (Kopie als Hintergrund-Session) |
| Nebenaufgabe, Hauptkontext nicht verschmutzen | **`/subtask <auftrag>`** (Subagent, meldet zurück) · `/btw <frage>` (Seitenfrage ohne Verlaufseintrag) |
| Kontext wird knapp | `/compact [anweisung]` · `/autocompact <tokens>` (Schwelle setzen — Anschluss an Loopmode-55/70/80-Regel) · `/context` (Anzeige) |
| Alternative ausprobieren ohne Verlauf zu verlieren | `/branch` (Abzweig der Konversation) · `/rewind` (Checkpoint zurück) |
| Qualität/Tempo steuern | `/effort <level>` · `/fast on\|off` · `/model` · `/advisor` (Zweitmodell-Beratung) |
| PR-/Review-Automation | `/autofix-pr` (Web-Session wacht über den PR) · `/code-review [ultra]` · `/security-review` · `/verify` |
| Groß-Refactor über viele Dateien | `/batch <auftrag>` (parallele Orchestrierung) |
| Großes Repo, Worktree soll nur Teile auschecken | `claude -w [name]` / `--worktree` plus in `.claude/settings.json` `{"worktree": {"sparsePaths": ["src"]}}` (git sparse-checkout, cone mode; belegt im Binary 2.1.302) |
| Kostendeckel für Headless-Läufe | `--max-budget-usd <betrag>` — **nur mit `--print`**. Ein `--max-budget-tokens` gibt es **nicht** (Binary 2.1.302, Stand 18.10.; TikTok-Behauptung falsch) |
| Sprachsteuerung | `/voice [hold\|tap\|off]` — UI-Kommando, nur mit claude.ai-Login und nur, wenn das Feature fürs Konto freigeschaltet ist (sonst ausgeblendet) |
| Selbstdiagnose | `/doctor` · `/insights` (HTML-Report über Sessions) · `/usage` · `/status` · `/tasks` |
| Session-Mobilität | `/remote-control` · `/teleport` (Web-Session ins Terminal) · `/desktop` · `/cd <pfad>` · `/add-dir` |
| Mehrere Hintergrund-Sessions parallel führen | **`claude agents`** (Agent View, Research Preview seit 2.1.139: laufend / „Needs input" / fertig auf einen Blick) · Start per `claude --bg "<auftrag>"` oder `/bg` — jede Session zieht eigenes Kontingent (10 parallel ≈ 10× Verbrauch); dasselbe Repo nur über Worktrees (`.claude/worktrees/`, legt Claude selbst an); „Needs input" geht über `notify_fallback` an die Zentrale bzw. aufs Handy (`rules/zentrale-meldungen.md`; `hooks/bg_needs_input_notify.py`), aber nur solange die Agent View offen ist |

## Übrige Kommandos (Verwaltung, selbsterklärend; Stand 14.08.2026)

`/help /clear /resume /export /copy /diff /config /settings /permissions /hooks /memory /mcp /plugin /reload-plugins
/reload-skills /keybindings /login /logout /model /privacy-settings /release-notes /bug /feedback /init /plan /debug
/import /deep-research /loop /dataviz /claude-api /fewer-permission-prompts /powerup /recap /focus /color /heapdump /exit
/upgrade /passes /mobile /chrome /ide /install-github-app /install-slack-app /design-sync /design-login /radio /simplify
/effort`.

Bundled Skills (`/loop`, `/code-review`, `/deep-research`, `/plan`, `/verify`, `/batch`, `/debug`, `/effort`, …) kann die
Session über das Skill-Tool selbst aufrufen; alles andere ist UI-Ebene → der Nutzer tippen lassen. Dispatch-Kollisionen
(`review`, `loop`, …) regelt `rules/skill-dispatch.md`.
