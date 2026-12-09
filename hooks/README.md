# Hooks — Verdrahtung

Die `settings.json` ist nicht Teil dieses Repos: sie enthält maschinenspezifische Pfade
und Berechtigungen. Diese Tabelle ersetzt sie als Referenz — sie wird bei jedem Sync aus der
real laufenden Konfiguration erzeugt und zeigt, an welchem Event jeder Hook hängt.

Ein Hook wird eingehängt, indem in `~/.claude/settings.json` unter `hooks.<Event>` ein
Eintrag mit `type: "command"` und dem Aufruf steht. Rückgabe über stdout als JSON;
`{"systemMessage": "..."}` erscheint im nächsten Turn als injizierte Notiz.


## SessionStart

| Hook | Matcher | Timeout | Zweck |
|---|---|---|---|
| `backup_health_check.py` | `startup|resume|clear|fork` | 10 | SessionStart Hook: warnt wenn das Memory-DB-Backup veraltet oder fehlgeschlagen ist. |
| `memory_start_probe.py` | `startup|resume|clear|fork` | 10 | SessionStart Hook: merkt sich ob der Memory-Service beim Session-Start erreichbar war. |
| `problems_banner.py` | `startup|resume|clear|fork` | 5 | SessionStart Hook: zeigt offene Probleme aus dem Problem-Tracker. |
| `project_scaffold.py` | `startup|resume|clear|fork` | 10 | SessionStart-Hook: richtet fehlende Projektstruktur automatisch ein. |
| `syncthing_project_notice.py` | `startup|resume|clear|fork` | 10 | SessionStart-Hook: Sync-Status-Hinweis fuer Sessions in Syncthing-gesyncten Ordnern. |
| `routine_digest.py` | `startup|resume|clear|fork` | — | routine_digest.py — SessionStart-Hook: Routine-Lage in die Session injizieren. |
| `handoff_inject.py` | `startup|resume|clear|fork` | 10 | SessionStart-Hook: ungelesene Handoffs im Arbeitsverzeichnis melden. |
| `rc-session-resume.py` | `startup|resume|clear|fork` | 10 | SessionStart (resume/startup): aktiv den letzten Stand injizieren, damit eine |
| `wissen_hook.py` | `startup|resume|clear|compact|fork` | 5 | wissen_hook — Einstieg des Wissenssystems (BAUPLAN_v4 B05, Phase M). |
| `rc_session_name.py` | `startup|resume` | 5 | SessionStart-Hook: gibt netcup-RC-Sessions ihren festen Namen zurück. |
| `clear_sicherung.py` | `clear` | 20 | Sichert vor jedem /clear eine kompakte Mitschrift (der Nutzer 09.12.2026 23:42). |

## UserPromptSubmit

| Hook | Matcher | Timeout | Zweck |
|---|---|---|---|
| `context_threshold_warning.py` | `—` | 5 | UserPromptSubmit Hook: aktiv-erzwingt /compact bei steigender Context-Auslastung. |
| `secret_leak_detector.py` | `—` | 5 | UserPromptSubmit Hook: erkennt API-Keys / Tokens / Secrets im User-Prompt. |
| `memory_delta_watch.py` | `—` | 10 | UserPromptSubmit Hook: erkennt Setup-Aenderungen anderer Sessions mid-session. |
| `agent_inbox.py` | `—` | 6 | UserPromptSubmit + PostToolUse (+ optional SessionStart) Hook: stellt Nachrichten zu. |
| `ultracode_advisor.py` | `—` | 10 | UserPromptSubmit-Hook: erinnert an ultracode/Multi-Agent-Schwarm wenn ein Task |
| `fastmode_hint.py` | `—` | 10 | UserPromptSubmit-Hook: weist auf Fast Mode (/fast) hin wenn sinnvoll. |
| `zeit_kontext.py` | `—` | 5 | zeit_kontext.py - UserPromptSubmit hook: active time awareness (der Nutzer 2026-11-13). |
| `wiederholungssperre.py` | `—` | 5 | Wiederholungssperre nach Ablehnung (der Nutzer 2026-11-14 10:46, „1 bis 5 ja“, Punkt 2). |
| `wissen_hook.py` | `—` | 2 | wissen_hook — Einstieg des Wissenssystems (BAUPLAN_v4 B05, Phase M). |

## PreToolUse

| Hook | Matcher | Timeout | Zweck |
|---|---|---|---|
| `destructive_command_blocker.py` | `Bash` | 5 | PreToolUse-Hook (Bash): blockt destruktive Kommandos via exit 2. |
| `grep_complexity_guard.py` | `Bash` | 5 | grep_complexity_guard.py — blockt das grep-Muster, das den Server lahmgelegt hat. |
| `wiederholungssperre.py` | `Bash` | 5 | Wiederholungssperre nach Ablehnung (der Nutzer 2026-11-14 10:46, „1 bis 5 ja“, Punkt 2). |
| `destructive_command_blocker.py` | `Monitor` | 5 | PreToolUse-Hook (Bash): blockt destruktive Kommandos via exit 2. |
| `important_edit_reminder.py` | `Edit|Write` | 5 | PreToolUse Hook (Edit/Write): Backup-Reminder bei wichtigen Files. |
| `secret_write_guard.py` | `Write|Edit|MultiEdit|Bash|Monitor|NotebookEdit` | 5 | PreToolUse Hook: blockt Secrets die CLAUDE in Dateien/Commands schreiben will. |
| `git_push_reminder.py` | `Bash` | 5 | PreToolUse Hook (Bash): Reminder bei git push wegen Token-Push-Verbot. |
| `enforce_read_tool.py` | `Bash` | 5 | PreToolUse-Hook (Bash): blockt REINE Datei-Reads via Shell und erzwingt das Read-Tool. |
| `wissen_hook.py` | `Bash|Edit|Write|MultiEdit|NotebookEdit` | 2 | wissen_hook — Einstieg des Wissenssystems (BAUPLAN_v4 B05, Phase M). |
| `auto_backup.py` | `Edit|Write|MultiEdit` | 10 | PreToolUse-Hook (Edit/Write/MultiEdit): Auto-Backup fuer Dateien ohne git. |
| `design_tor.py` | `Artifact|SendUserFile` | 10 | design_tor: Tor fuer sichtbare Ergebnisse (G247 Phase 2, Baustein B6). |

## PostToolUse

| Hook | Matcher | Timeout | Zweck |
|---|---|---|---|
| `review_reminder.py` | `Edit|Write` | 10 | PostToolUse Hook (Edit/Write): Review-Reminder bei sicherheits-/integritäts- |
| `agent_inbox.py` | `—` | 6 | UserPromptSubmit + PostToolUse (+ optional SessionStart) Hook: stellt Nachrichten zu. |
| `design_tor.py` | `Edit|Write|MultiEdit` | 10 | design_tor: Tor fuer sichtbare Ergebnisse (G247 Phase 2, Baustein B6). |

## PostToolUseFailure

| Hook | Matcher | Timeout | Zweck |
|---|---|---|---|
| `toolfailure_memory_logger.py` | `—` | 8 | PostToolUseFailure Hook: Tool-Fehler loggen, Memory-Write-Fails aktiv flaggen. |
| `stuck_detector.py` | `*` | — | PostToolUseFailure Hook: Festgefahren-Erkennung -> Pflicht-Websuche. |

## Stop

| Hook | Matcher | Timeout | Zweck |
|---|---|---|---|
| `session_logger.py` | `—` | 10 | Stop Hook: loggt Session-Statistiken + persistiert Tier-1-Session-Memory. |
| `context_canary.py` | `—` | — | Stop-Hook: Context-Canary — erkennt stillen Instruktions-Drift vor der ersten Halluzination. |
| `empfang_erinnerung.py` | `—` | 10 | Stop-Hook: Erinnerung an die Empfangsbestaetigung (rules/session-disziplin.md, „Empfang bestaetigen“). |
| `session_snapshot.py` | `—` | 5 | session_snapshot.py — Stop-Hook: Stand jeder Session am Zugende (der Nutzer 15.11.2026 06:34, G252-Ausbau). |
| `wissen_schreibpflicht.py` | `—` | 10 | wissen_schreibpflicht.py — Stop-Hook: Sessions halten Dauerhaftes fest, bevor sie den Zug beenden. |
| `ankuendigung_ohne_tat.py` | `—` | 10 | ankuendigung_ohne_tat.py — Stop-Hook (der Nutzer 05.12.2026 16:28 über Audio_Setup: „wieso aktuell gerne die Sessions nicht |
| `zeitangabe_pruefen.py` | `—` | 10 | zeitangabe_pruefen.py — Stop-Hook (der Nutzer 09.12.2026 11:58, Hebel B aus ZEITMESSUNG_BILANZ_2026-12-09.md). |
| `sprache_waechter.py` | `—` | 10 | sprache_waechter.py — Stop-Hook: blockt eine überwiegend englische Schlussantwort einmal. |
| `design_tor.py` | `—` | 10 | design_tor: Tor fuer sichtbare Ergebnisse (G247 Phase 2, Baustein B6). |

## StopFailure

| Hook | Matcher | Timeout | Zweck |
|---|---|---|---|
| `stopfailure_logger.py` | `—` | 8 | StopFailure Hook: API-Fehler am Turn-Ende loggen (rate_limit, overloaded, auth). |

## SubagentStop

| Hook | Matcher | Timeout | Zweck |
|---|---|---|---|
| `subagent_tracer.py` | `—` | 10 | SubagentStop-Hook: tracet jeden Sub-Agent-Run in eine JSONL. |

## PreCompact

| Hook | Matcher | Timeout | Zweck |
|---|---|---|---|
| `precompact_backup.py` | `—` | 15 | PreCompact Hook: Backup juengstes STATUS + Review-Master + Backlog vor Compact. |
| `precompact_memory.py` | `—` | 12 | PreCompact Hook: erzwingt einen Session-Checkpoint-Memory-Write vor JEDEM /compact. |

## SessionEnd

| Hook | Matcher | Timeout | Zweck |
|---|---|---|---|
| `session_end.py` | `—` | 12 | SessionEnd-Hook: finaler Session-Rollup-Memory beim echten Session-Ende. |
| `clear_sicherung.py` | `clear` | 20 | Sichert vor jedem /clear eine kompakte Mitschrift (der Nutzer 09.12.2026 23:42). |

## Notification

| Hook | Matcher | Timeout | Zweck |
|---|---|---|---|
| `discord_notify.py` | `^(?!agent_needs_input$)` | — | Notification Hook: wartende Sessions an die Zentrale melden (Dateiname bleibt aus Verdrahtungsgruenden). |
| `bg_needs_input_notify.py` | `agent_needs_input` | 30 | Notification-Hook: Discord-Meldung, wenn eine Hintergrund-Session auf Eingabe wartet. |

## PermissionDenied

| Hook | Matcher | Timeout | Zweck |
|---|---|---|---|
| `wiederholungssperre.py` | `Bash` | 5 | Wiederholungssperre nach Ablehnung (der Nutzer 2026-11-14 10:46, „1 bis 5 ja“, Punkt 2). |

## Nicht in dieser Tabelle

Diese Hooks der laufenden Konfiguration fehlen bewusst (installationsgebunden oder persönlich): `claude_status_hook.py`, `knapp_de.py`.

Die Dateien unter `hooks/tests/` sind Smoke-Tests der Hooks selbst und werden nicht eingehängt.
