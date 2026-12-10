#!/usr/bin/env python3
"""routine_audit.py — Laufen die Server-Routinen planmaessig? (der Nutzer 2026-08-14)

Zweck: der Nutzer sieht die Server-Routinen nicht. Diese Pruefung beantwortet pro Routine
zwei Fragen — ist sie planmaessig gelaufen, und braucht sie etwas von der Nutzer.

WICHTIG, Evidenz-Modell (der Grund, warum das kein Dreizeiler ist):
Nicht jede Routine schreibt bei jedem Lauf ins Log. Zwei Sorten:

  * "append"      — schreibt JEDEN Lauf (autoupdate, hook_suggest, tool_scout).
                    Log-mtime ist ein gueltiger Beleg; zu alt = ueberfaellig.
  * "event_only"  — schreibt NUR bei Ereignis (`pipeline_selfcheck --quiet` loggt
                    nur Warnungen, `sweep_watchdog` nur bei Daemon-Neustart).
                    Stille heisst hier GESUND. Log-mtime als Beleg zu nehmen waere
                    ein Fehlalarm — genau der Irrtum, der am 2026-08-14 fast zu
                    einer Falschmeldung gefuehrt haette.

Systemd-Timer liefern `LastTriggerUSec` direkt — das ist der harte Beleg, dort
braucht es keine Heuristik.

Seit 2026-10-21 (E1/S6, BAUPLAN_v4 Teil 4) zwei weitere Arten, weil mtime allein
Ausfaelle fuer gesund hielt (ein Lauf mit ERR haelt die Log-mtime frisch; die Outbox
war `event_only` und lag 56 Tage voll, ohne dass es auffiel):

  * "report_status" — Beleg ist der juengste eigene Report `<name>_<YYYY-MM-DD>.md`
                    in ROUTINE_REPORTS. Status WARN/FAIL = Problem, auch wenn er frisch
                    ist; zu alt = ueberfaellig. Vorgesehen fuer alle `wissen_*`.
  * "dir_age"       — Beleg ist das Alter der aeltesten Datei in einem Verzeichnis
                    (Muster `glob`). Aelter als `max_h` = Problem (Puffer laeuft nicht ab).

Stillgelegte Routinen stehen in RETIRED (nicht in CRON_ROUTINES/TIMERS), damit weder
der Audit sie als ueberfaellig meldet noch routine_selbstpruefung als "registriert, aber
nicht geplant". Sie erscheinen nur im MD-Digest unter "Stillgelegt".

Ausgabe: kompakter Text auf stdout (fuer SessionStart-Hook + Claude) und, mit
--write-md, ein Digest nach ~/projects/Skills_&_Co/ROUTINE_REPORTS/.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

HOME = Path.home()
PROJECT = HOME / "projects" / "Skills_&_Co"
REPORTS = PROJECT / "ROUTINE_REPORTS"
STATE = HOME / ".claude" / "state" / "routine_audit_seen.json"
NOW = datetime.now(timezone.utc)

# name -> Plan, Evidenz-Art, Pfad, Toleranz (Stunden), Notiz
# Toleranz = Plan-Intervall + Puffer; woechentlich => 8 Tage.
CRON_ROUTINES = [
    # 2026-10-21 Wissenssystem Phase 0a-5 (der Nutzer-Ja): stuendlicher Zaehler fuer Abloesung + Korpus,
    # befristet bis Stichtag A (dann aus der crontab und hierher nach RETIRED).
    {"name": "wissen_zaehler", "plan": "stuendlich :07", "kind": "append",
     "path": HOME / ".local/share/wissen/abloesung.tsv", "max_h": 2,
     "since": "2026-10-21"},
    # Wissenssystem Phase 1 (BAUPLAN_v4 Anh. F): Eigenbericht ueber routine_md.sh, nicht routine_wrap
    {"name": "wissen_commit", "plan": "stuendlich :17", "kind": "append",
     "path": HOME / ".claude/logs/wissen_commit.log", "max_h": 3, "since": "2026-10-21"},
    {"name": "wissen_pflege", "plan": "taeglich 03:15", "kind": "append",
     "path": HOME / ".claude/logs/wissen_pflege.log", "max_h": 30, "since": "2026-10-21"},
    {"name": "n8n_autoupdate", "plan": "taeglich 04:00", "kind": "append",
     "path": HOME / "n8n_stack/logs/autoupdate.log", "max_h": 30},
    {"name": "exposure_watch", "plan": "taeglich 07:25", "kind": "append",
     "path": HOME / ".claude/logs/exposure_watch.log", "max_h": 30,
     "since": "2026-08-17"},
    {"name": "weekly_hook_suggest", "plan": "Mo 08:00", "kind": "append",
     "path": HOME / ".claude/logs/weekly_hook_suggest.log", "max_h": 8 * 24},
    {"name": "weekly_transcript_dreamer", "plan": "So 04:50", "kind": "append",
     "path": HOME / ".claude/logs/weekly_transcript_dreamer.log", "max_h": 8 * 24,
     "since": "2026-10-01"},
    {"name": "hook_health_check", "plan": "Mo 07:30", "kind": "append",
     "path": HOME / ".claude/logs/hook_health_cron.log", "max_h": 8 * 24},
    {"name": "weekly_tool_scout", "plan": "Mo 08:30", "kind": "append",
     "path": HOME / ".claude/logs/weekly_tool_scout.log", "max_h": 8 * 24,
     "since": "2026-08-13"},
    {"name": "pipeline_sync_reviewed", "plan": "Mo 06:17", "kind": "append",
     "path": HOME / "n8n_stack/logs/sync_reviewed.log", "max_h": 8 * 24,
     "since": "2026-08-12"},
    {"name": "resolve_unlinked_tools", "plan": "Mo 06:40", "kind": "append",
     "path": HOME / "n8n_stack/logs/resolve_tools.log", "max_h": 8 * 24,
     "since": "2026-08-13"},
    {"name": "scraper_health", "plan": "Mi 07:05", "kind": "append",
     "path": HOME / "n8n_stack/logs/scraper_health.log", "max_h": 8 * 24,
     "since": "2026-08-17",
     "note": "prueft nach, ob die Scraper-Fixes a4bf740/cb9d9fe halten "
             "(0-URL-Quote und EPIPE gegen die Ausgangslage 62 % / 3 in 5 Tagen)"},
    {"name": "uym_watch", "plan": "alle 15 min", "kind": "event_only",
     "path": HOME / ".claude/logs/uym_watch.log", "since": "2026-11-18",
     "note": "MB295 V1: meldet nur bei Ausfall/Rückkehr von uym-memory; Stille = erreichbar"},
    {"name": "oneshot_watch", "plan": "alle 5 min (botuser-cron)", "kind": "append",
     "path": Path("/home/botuser/.cache/oneshot_watch_state.json"), "max_h": 1,
     "since": "2026-12-01",
     "note": "Discord_Bots-Gebiet (Quelle scripts/oneshot_watch.py, Review F014): meldet "
             "fehlgeschlagene Oneshot-/Timer-Units in den Admin-Kanal. Schreibt die "
             "Zustandsdatei bei jedem Lauf, ihre mtime ist der Beleg; Log ist fuer marco "
             "nicht lesbar, Report-Pflicht entfaellt mangels Schreibrecht nach ROUTINE_REPORTS"},
    {"name": "limit_sparmodus", "plan": "alle 10 min", "kind": "event_only",
     "path": HOME / ".claude/logs/limit_sparmodus.log", "since": "2026-12-01",
     "note": "Wochenlimit-Schutz (der Nutzer 01.12. 07:21 MB327): ab 85 % Flag limit_sparmodus.on, Arbeitsbloecke pausieren; loggt nur bei Wechsel/Fehler, Stille = unter der Schwelle"},
    {"name": "pa_backup_probe", "plan": "sonntags 04:20", "kind": "append",
     "path": HOME / ".claude/logs/pa_backup_probe.log", "max_h": 192, "since": "2026-12-01",
     "note": "AOS-PA-06 (der Nutzer 01.12. 07:22 MB368): Restore-Probe der PA-Sicherung, Gebiet Personal-Agent-OSS-Server"},
    {"name": "codex_cli_update_pc", "plan": "Mo 04:50 (PC, Windows-Aufgabe)", "kind": "append",
     "path": REPORTS / "codex_cli_update_pc_*.md", "max_h": 8 * 24, "since": "2026-12-08",
     "note": "PC-Gegenstück zu codex_cli_update (der Nutzer 01.12. 07:23); Aufgabe legt Setup PC nach des Nutzers direktem Ja an"},
    {"name": "memory_pressure_watch", "plan": "alle 5 min", "kind": "event_only",
     "path": HOME / ".claude/logs/memory_pressure.log",
     "note": "meldet nur bei Druck; Stille = Slice unter der Drossel"},
    # G252 Phase 1 (14.11.2026): Eingang der Zentrale. Cron-Zeilen setzt die Zentrale (Bericht G252_PHASE1).
    {"name": "zentrale_fegen", "plan": "taeglich 03:50", "kind": "append",
     "path": HOME / ".claude/logs/zentrale_fegen.log", "max_h": 30, "since": "2026-11-14",
     "note": "Ablauf + Rotation des Eingangs, eine Statuszeile je Lauf"},
    {"name": "zentrale_buendel", "plan": "alle 5 min", "kind": "event_only",
     "path": HOME / ".claude/logs/zentrale_buendel.log",
     "note": "liefert wartende ENTSCHEIDUNG-Pushes nach; loggt nur bei Versand/Fehler"},
    {"name": "eingang_wecken", "plan": "alle 15 min", "kind": "event_only",
     "path": HOME / ".claude/logs/eingang_wecken.log",
     "note": "weckt die Zentrale bei ungeprueften Meldungen; loggt nur bei Wecken/Schliessen/Fehler"},
    {"name": "nightporch_lernen", "plan": "alle 20 min", "kind": "event_only",
     "path": HOME / ".local/state/personal-agent/nightporch/stand.md",
     "note": "Stufe 0: liest MARCO_BLOCK.md, entscheidet nichts; Gebiet Nightporch-Agent-Server"},
    {"name": "pipeline_selfcheck", "plan": "alle 30 min", "kind": "event_only",
     "path": HOME / "n8n_stack/logs/selfcheck.log",
     "note": "--quiet: loggt nur Warnungen, Stille = gesund"},
    {"name": "lyra_weekly_check", "plan": "Mo 09:00", "kind": "append",
     "path": HOME / ".claude/logs/lyra_weekly_check.log", "max_h": 8 * 24,
     "since": "2026-08-25",
     "note": "vom PC uebernommen. Recherchiert zwei Pflicht-Fenster (Anthropic + "
             "OpenAI/Codex) und wendet Edits ab Konfidenz MITTEL auf den Lyra-Skill "
             "an; Bericht in LYRA_WEEKLY/. Als Desktop-Aufgabe fiel sie zweimal "
             "unbemerkt aus, weil eine solche Routine ihren Ausfall nicht meldet"},
    # memory_consolidate: seit 2026-10-21 in RETIRED (E1/S3).
    {"name": "routine_selbstpruefung", "plan": "So 07:50", "kind": "event_only",
     "path": HOME / ".claude/logs/routine_selbstpruefung.log",
     "note": "prueft die Verdrahtung aller Routinen inklusive der eigenen; Stille = "
             "nichts verrutscht. Selbsteinschluss statt zweiter Aufsichtsebene — eine "
             "Aufsicht ueber die Aufsicht waere ein unendlicher Regress"},
    {"name": "mcp_log_secret_purge", "plan": "taeglich 07:35", "kind": "event_only",
     "path": HOME / ".claude/logs/mcp_log_secret_purge.log",
     "note": "raeumt MCP-Debug-Logs weg, die X-API-Key/Bearer im Klartext enthalten; "
             "Stille = nichts gefunden. Angelegt 2026-08-23, weil die eingebaute "
             "Bereinigung nur in gestarteten Projekten greift und in ruhenden Ordnern "
             "Schluessel seit dem 09.07. lagen"},
    {"name": "memory_liveness", "plan": "alle 5 min", "kind": "event_only",
     "path": HOME / ".claude/logs/memory_liveness.log",
     "note": "echter HTTP-Request gegen /api/health statt is-active; Stille = Dienst "
             "antwortet. Zwei Fehlschlaege in Folge loesen einen py-spy-Stack-Dump aus "
             "(Anlass: 74-min-Blockade am 18.08., Unit meldete durchgehend active)"},
    # 2026-10-21 E1/S6: event_only -> dir_age. Die Zeile lief vom 25.08. bis 20.10. nie
    # (`%` in der crontab), die Stille sah gesund aus, 33 Payloads lagen bis zu 56 Tage.
    {"name": "memory_outbox_flush", "plan": "taeglich 07:23", "kind": "dir_age",
     "path": HOME / ".claude/state/memory_outbox", "glob": "*.json", "max_h": 48,
     "note": "reicht gepufferte Memory-Payloads nach; Beleg ist das Alter der aeltesten "
             "Puffer-Datei (> 48 h = Flush laeuft nicht oder scheitert). "
             "Angelegt 2026-08-20, weil der Flusher auf netcup keinen Aufrufer hatte "
             "(die Routine dazu laeuft nur auf dem PC, ~/.claude/state synct nicht) "
             "und 67 Payloads seit dem 14.07. mit attempts=0 liegenblieben"},
    # System Diagnose 09.12.2026 (MB441, der Nutzer 12:29): o2-Leitung stündlich, meldet nur bei Statuswechsel (--quiet-ok).
    {"name": "o2_watch", "plan": "stündlich :13", "kind": "event_only", "cron_match": "routine_wrap.sh o2_watch",
     "path": HOME / ".local/state/o2_watch", "note": "Report nur bei Statuswechsel, Stille = Leitung OK"},
    {"name": "sweep_watchdog", "plan": "alle 5 min", "kind": "event_only",
     "path": HOME / "n8n_stack/logs/sweep_watchdog.log",
     "note": "loggt nur bei Daemon-Neustart, Stille = Daemon laeuft"},
    # 2026-10-24 (UYM-Session, der Nutzer-Freigabe): Feedback Nutzerin A/Nutzer B von uym-memory holen.
    # Log bleibt im Normalbetrieb leer (event_only waere blind, vgl. memory_outbox_flush) ->
    # Beleg ist die State-Datei, die jeder Lauf alle 5 min schreibt.
    {"name": "uym_feedback_pull", "plan": "alle 5 min", "kind": "append",
     "path": HOME / ".claude/state/uym_feedback_pull.json", "max_h": 1, "since": "2026-10-24",
     "note": "holt /srv/uym-feedback von uym-memory nach FEEDBACK/inbox.md + mcp-memory; "
             "Report nur bei neuem Feedback/Fehler; State-mtime ist der Lauf-Beleg"},
    # 2026-10-27 (der Nutzer-Auftrag): wartet auf Tailscale-Fix (Funnel ohne oeffentlichen DNS-Eintrag),
    # damit der Connector von nginx/DuckDNS zurueck auf Funnel ziehen kann. Meldet nur, stellt nicht um.
    {"name": "tailscale_funnel_watch", "plan": "taeglich 07:10", "kind": "append",
     "path": HOME / ".claude/logs/tailscale_funnel_watch.log", "max_h": 30, "since": "2026-10-27",
     "note": "prueft oeffentliches DNS + Funnel-Abruf von aussen + GitHub-Issues; Discord bei Erfolg"},
    # 2026-11-07 (Meldung uym-setup-Session): taeglicher UYM-Serverbericht; Cron setzt der Nutzer selbst.
    {"name": "uym_server_report", "plan": "taeglich 07:30", "kind": "append",
     "path": HOME / ".claude/logs/uym_server_report.log", "max_h": 30, "since": "2026-11-08",
     "note": "projects/uym-setup/server/uym_server_report.sh; schreibt eigenen Report via routine_md.sh"},
    # 2026-12-08 (MB536, Meldung uym-setup): holt das Ergebnis des Auto-Neustarts von uym-memory lesend ab.
    # Schreibt nur bei Befund (BRAUCHT/erzwungen) ins Log, deshalb event_only.
    {"name": "uym_reboot_melden", "plan": "taeglich 06:45", "kind": "event_only",
     "path": HOME / ".claude/logs/uym_reboot_melden.log", "since": "2026-12-08",
     "note": "projects/uym-setup/server/uym_reboot_melden.sh; routine_wrap --quiet-ok"},
    # 2026-11-11 (der Nutzer: durchgehende Konsistenz): Projekt-CLAUDE.md gegen claude_md_drift_muster.json.
    # Schreibt seinen Report selbst; Log bekommt bei jedem Lauf die Zählzeile. Cron setzt der Nutzer.
    {"name": "claude_md_konsistenz", "plan": "woechentlich Mo 07:20", "kind": "append",
     "path": HOME / ".claude/logs/claude_md_konsistenz.log", "max_h": 8 * 24, "since": "2026-11-16",
     "note": "rules/setup-konsistenz.md; Funde = veraltete Setup-Aussagen in Projekt-CLAUDE.md"},
    # 2026-11-15 (der Nutzer 14.11. 23:42: Setup woechentlich auf Aktualitaet pruefen, Anlass 5h-Fenster in Skills):
    # Drift in Skills/Rules/Templates, wz-Faktenalter, Claude-Code-Neuerungen, gesperrte Werkzeuge. Ohne claude -p.
    {"name": "setup_aktualitaet", "plan": "woechentlich So 06:30", "kind": "append",
     "path": HOME / ".claude/logs/setup_aktualitaet.log", "max_h": 8 * 24, "since": "2026-11-15",
     "note": "~/.claude/scripts/setup_aktualitaet.py ueber routine_wrap.sh (Stufe 1 mechanisch, Stufen 2/2b/3 per claude -p + Codex in setup_pruefung_modell.py); Bedarf als BRAUCHT-Zeilen, Gesamtbericht ROUTINE_REPORTS/SETUP_PRUEFUNG_<datum>.md"},
    # 2026-11-13 (Wissenssystem Stufe 2, V6): woechentlicher Vorschlagslauf, meldet nur (Drift, Widersprueche,
    # kaputte Kanten, Ausmustern, Waisen). Schreibt seinen Report selbst; Cron setzt der Nutzer (Zeile im Bericht).
    {"name": "wissen_vorschlaege", "plan": "woechentlich So 05:40", "kind": "append",
     "path": HOME / ".claude/logs/wissen_vorschlaege.log", "max_h": 8 * 24, "since": "2026-11-15",
     "note": "~/.claude/scripts/wissen/wz_vorschlaege.py; setzt keine Links, Deckel 15 Vorschlaege"},
    # 2026-11-13 (der Nutzer-Auftrag Postfach ChatGPT -> Claude): claude -p nur lesend im Projekt Personal_Agent_OSS,
    # genau ein naechster Schritt, Ergebnis per Postfach an agent-os. Cron setzt der Nutzer (Zeile im Bericht).
    {"name": "agent_os_montag", "plan": "woechentlich Mo 10:30", "kind": "append",
     "path": HOME / ".claude/logs/agent_os_montag.log", "max_h": 8 * 24, "since": "2026-11-16",
     "note": "~/.claude/scripts/agent_os_montag.sh; Schritte in Skills_&_Co/AGENT_OS_SCHRITTE.md. Einzige "
             "Agent-OS-Routine: der Projekt-Kompass liest die Schritte nur und schickt montags keinen eigenen "
             "agent-os-Schritt (ChatGPT meldet erst Mo ~09:00, der Kompass laeuft 07:45)"},
    # 2026-11-13 (der Nutzer: taeglich 2-3 Kleinigkeiten, Rest laeuft ohne ihn): claude -p sonnet ohne Werkzeuge,
    # schreibt eigenen Report + Discord + Postfach-Schritt je Hauptrolle. Laeuft nicht ueber routine_wrap.
    {"name": "projekt_kompass", "plan": "taeglich 07:45", "kind": "append",
     "path": HOME / ".claude/logs/projekt_kompass.log", "max_h": 30, "since": "2026-11-14",
     "note": "~/.claude/scripts/projekt_kompass.sh; Spez POSTFACH_SPEZ_2026-11-13.md Abschnitt Tägliche Projekt-Routine"},
    # 2026-11-13 (der Nutzer-Ja Autostart der 4 Hauptsessions): geplante Anstoesse skills/cod/agent-os/uym,
    # 09:30-10:00 und 14:30-15:00, je ein Haiku-Lauf. Jeder Lauf schreibt eine Zeile ins gemeinsame Log.
    {"name": "session_anstoss", "plan": "taeglich 09:30/09:40/09:50/10:00 + 14:30/14:40/14:50/15:00",
     "kind": "append", "path": HOME / ".claude/logs/session_anstoss.log", "max_h": 30, "since": "2026-11-14",
     "note": "~/.claude/scripts/session_anstoss.sh <rolle>; routine_wrap --quiet-ok (Report nur bei Fehler)"},
    {"name": "agent_msg_notify", "plan": "alle 10 min", "kind": "event_only",
     "path": HOME / ".claude/logs/agent_msg_notify.log",
     "note": "loggt nur, wenn Codex-Nachrichten >10 min unabgeholt sind (seit 2026-09-29)"},
    # 2026-10-21 (der Nutzer-Auftrag, Anlass netcup-PHP-Advisory): installierte Versionen gegen OSV.
    # Schreibt seinen Report selbst (routine_wrap mit --quiet-ok nur als Absturznetz) -> Beleg = Report.
    {"name": "cve_watch", "plan": "taeglich 06:40", "kind": "append",
     "path": REPORTS / "cve_watch_*.md", "max_h": 30, "since": "2026-10-22",
     "note": "dpkg/npm/PyPI/Go gegen api.osv.dev; Discord nur bei neuem HIGH/CRITICAL "
             "oder gescheitertem Scan; Zustand ~/.local/share/cve_watch/state.json"},
    # 2026-11-15: E4 Off-Host-Sicherung nach Google Drive (gdrive_crypt:)
    {"name": "n8n_nightly_backup", "plan": "taeglich 04:10", "kind": "append", "path": Path("$HOME/n8n_stack/logs/nightly_backup.log"), "max_h": 30, "since": "2026-11-17"},
    {"name": "pa_backup", "plan": "taeglich 03:50", "kind": "append", "path": HOME / ".claude/logs/pa_backup.log", "max_h": 30, "since": "2026-11-16"},
    {"name": "gdrive_offsite", "plan": "taeglich 04:20", "kind": "append",
     "path": HOME / ".claude/logs/gdrive_offsite.log", "max_h": 30, "since": "2026-11-15"},
    # 2026-11-25 (der Nutzer 22:17): Abend-Uebersicht per Push, claude -p sonnet ohne Werkzeuge, schreibt Report selbst.
    {"name": "abend_uebersicht", "plan": "taeglich 21:30", "kind": "append",
     "path": HOME / ".claude/logs/abend_uebersicht.log", "max_h": 30, "since": "2026-11-26",
     "note": "~/.claude/scripts/abend_uebersicht.sh; Quellen Sammelmappe, Snapshots, Eingang, Routinen, PROGRESS, "
             "der Nutzer-Block; Aus: flags/abend_uebersicht.off"},
    # 2026-11-13: Aufbewahrung .bak (rules/backup-aufbewahrung.md), cron by der Nutzer
    {"name": "backup_prune", "plan": "taeglich 04:50", "kind": "append",
     "path": HOME / ".claude/logs/backup_prune.log", "max_h": 30, "since": "2026-11-14"},
    {"name": "site_anatomy_sweep", "plan": "taeglich 04:35", "kind": "append",
     "path": HOME / ".claude/logs/site_anatomy_sweep.log", "max_h": 30, "since": "2026-11-18"},
    # 2026-11-13: CoD-DB-Update-Check (cron 07:23, ohne Wrapper) fehlte im Audit (Inventur offene Punkte)
    {"name": "cod_db_update_check", "plan": "taeglich 07:23", "kind": "append",
     "path": HOME / "projects/CoD_Waffen_DB/cod_db_deltas_v2/_raw/update_check.log", "max_h": 30,
     "since": "2026-11-13", "cron_match": "daily_update_check.py"},
    {"name": "codex_rc_watch", "plan": "taeglich 08:40", "kind": "append",
     "path": HOME / ".claude/logs/codex_rc_watch.log", "max_h": 30, "since": "2026-09-29"},
    # 2026-12-01 (der Nutzer 07:23: „Immer automatisch auf neuere Modelle aktualisieren“, Codex). Jeder Lauf schreibt
    # mindestens die Kopfzeile ins Log (auch bei „übersprungen“) -> append.
    {"name": "codex_cli_update", "plan": "Mo 04:45", "kind": "append",
     "path": HOME / ".claude/logs/codex_cli_update.log", "max_h": 8 * 24, "since": "2026-12-01",
     "note": "~/.claude/scripts/codex_cli_update.sh (flock -n): codex update, dann --version/doctor/debug models, "
             "bei Fehlschlag Symlink current zurueck + BRAUCHT; behaelt current + vorige Release, aeltere nach "
             "~/.local/share/codex_cli_update/_archive_releases (nie rm). Trockentest: --pruefen"},
    # 2026-12-01 (der Nutzer 15:23: „öfters prüfen ob da was verfügbar ist, im Oktober sind 200 Dollar abgelaufen“).
    # Jeder Lauf schreibt eine Statuszeile ins Log -> append.
    {"name": "guthaben_frist", "plan": "taeglich 09:05", "kind": "append",
     "path": HOME / ".claude/logs/guthaben_frist.log", "max_h": 30, "since": "2026-12-01",
     "note": "~/.claude/scripts/guthaben_frist.py: Ablaufliste ~/.claude/state/guthaben_fristen.json (von Hand bzw. "
             "per `neu`/`erledigt`/`liste` gepflegt, keine Anbieter-API); BRAUCHT + rc-notify 14/7/2/1/0 Tage vor "
             "Ablauf (≤ 2 Tage ALARM), am 1. des Monats Monatscheck. Test: GUTHABEN_FRISTEN_DATEI, GUTHABEN_FRIST_TROCKEN=1"},
    # 2026-12-02 auf Meldung der Trading-Session (Audit T-45/T-46, MB426, crontab von der Nutzer 01:03 gesetzt)
    {"name": "trading_backup", "plan": "taeglich 03:30", "kind": "report_status", "max_h": 30,
     "since": "2026-12-02",
     "note": "~/projects/Trading/scripts/cron_run.sh backup --tag nightly --keep 14 --report: ledger.db + candles.db "
             "nach ~/.local/share/trading-bot/backups/nightly (gleiche Platte; Kopie ausser Haus offen)"},
    # 2026-12-02 auf Meldung der DiscordBots-Session (#97, der Nutzer 10:40: Mails auf ntfy): Report nur bei Ereignis
    {"name": "discordbots_meldungen", "plan": "User-Units .path + .timer (jede Minute)", "kind": "report_status",
     "max_h": 24 * 30, "since": "2026-12-02",
     "note": "~/projects/Discord_Bots/systemd/user/discordbots-meldungen.*: /home/botuser/meldungen -> rc-notify "
             "('Discord-Bots: ...'); Report nur bei Ereignis, daher grosses max_h"},
    # 2026-12-02 der Nutzer 09:30: guenstige Server-Angebote beobachten, Push sofort, der Nutzer bestellt selbst
    {"name": "server_angebot_watch", "plan": "stuendlich :23", "kind": "report_status", "max_h": 3,
     "since": "2026-12-02",
     "note": "~/.claude/scripts/server_angebot_watch.py: Hetzner-Serverboerse (live_data_sb.json), Treffer "
             "<= 56 EUR brutto, >= 32 GB, SSD >= 480 GB, Einzelkern >= 3840 -> ALARM-Push 'Server-Angebot:'; "
             "State ~/.claude/state/server_angebot_watch.json"},
    # 2026-12-02 auf Meldung der DiscordBots-Session (der Nutzer 08:14: Waechter weckt die Session nur bei Fehlern)
    {"name": "discordbots_journal_waechter", "plan": "Dienst (taeglicher Report)", "kind": "report_status",
     "max_h": 30, "since": "2026-12-02",
     "note": "User-Unit discordbots-journal-waechter.service (journalctl -f auf Bots und Spielserver, 2 min buendeln, "
             "hoechstens 1 Weckruf je 15 min ueber session_anstoss.sh discordbots --alarm <datei>)"},
    # 2026-12-02 auf Meldung der N8N-Session (MB421, crontab von der Nutzer 01:08 gesetzt)
    {"name": "tiktok_unsave", "plan": "taeglich 14:17", "kind": "append",
     "path": HOME / "n8n_stack/logs/unsave.log", "max_h": 30, "since": "2026-12-02",
     "note": "~/n8n_stack/scripts/pipeline_unsave.py --execute ueber routine_wrap.sh: hoechstens 5 je Lauf, "
             "30-120 s Abstand, Login-Check vorab (rc 3 ohne Klick, wenn der letzte Saved-Scrape aelter als 12 h ist)"},
    # 2026-10-18 auf Meldung der Trading-Session: Paper-Trading-Bot (~/projects/Trading).
    # Alle drei teilen ein monatlich rotiertes Log -> Beleg ist der eigene Report je Routine.
    {"name": "trading_crypto", "cron_match": "cron_run.sh run --market crypto", "plan": "taeglich 08:00+20:00", "kind": "append",
     "path": REPORTS / "trading_crypto_*.md", "max_h": 30, "since": "2026-10-19"},
    {"name": "trading_stocks", "cron_match": "cron_run.sh run --market stocks", "plan": "Mo-Fr 16:00+20:45", "kind": "append",
     "path": REPORTS / "trading_stocks_*.md", "max_h": 4 * 24, "since": "2026-10-19",
     "note": "4 Tage Toleranz, damit Wochenende plus ein Feiertag keinen Alarm ausloesen"},
    {"name": "trading_review", "cron_match": "cron_run.sh review", "plan": "Fr 22:30", "kind": "append",
     "path": REPORTS / "trading_review_*.md", "max_h": 8 * 24, "since": "2026-10-23"},
    # 2026-12-04 (der Nutzer 14:13): Wochenbericht Leistung aus host-cpu-watch (Minuten-Verlauf) und host-memory-watch;
    # BRAUCHT bei steal > 3 %, CPU-Druck > 10 % oder > 120 Minuten über 80 % CPU. Erster Lauf Mo 07.12.
    {"name": "host_leistung", "cron_match": "routine_wrap.sh host_leistung", "plan": "Mo 08:10", "kind": "append",
     "path": REPORTS / "host_leistung_*.md", "max_h": 8 * 24, "since": "2026-12-07"},
    # der Nutzer 09.12.2026 11:58 (Hebel A, ZEITMESSUNG_BILANZ_2026-12-09.md): Arbeitszeit aller Sessions aus den Transkripten.
    {"name": "zeit_auto", "cron_match": "routine_wrap.sh zeit_auto", "plan": "taeglich 23:50", "kind": "append",
     "path": REPORTS / "zeit_auto_*.md", "max_h": 26, "since": "2026-12-10"},
    {"name": "codex_zombie_guard", "plan": "alle 15 min", "kind": "event_only",
     "path": HOME / ".claude/logs/codex_zombie_guard.log",
     "note": "loggt nur bei >500 Zombies unter dem Codex-app-server (Bug #43256) + Neustart"},
    # 2026-11-14 (der Nutzer MB155-158): PC-Windows-Aufgabe GamebotGitBackup, Skript gamebot_git_backup.py.
    # Laeuft am PC, der Report kommt per projects-sync -> Beleg ist der Report (wie cve_watch).
    {"name": "gamebot_git_backup", "plan": "taeglich 03:20 (PC, Windows-Aufgabe)", "kind": "append",
     "path": REPORTS / "gamebot_git_backup_*.md", "max_h": 30, "since": "2026-11-15",
     "note": "Snapshot + Bundle der Gamebot-Repos nach F:\\GitBackup\\gamebots; vor BackupPrunePC 03:40. "
             "Ohne Report > 30 h: PC aus oder Aufgabe defekt (Setup PC)"},
    # 2026-11-15 (der Nutzer 14.11. 23:52 über Setup Server): PC-Windows-Aufgabe SetupPruefungPC, Skript
    # setup_pruefung_pc.py, Antwort auf SETUP_SPIEGEL/PC_AUFTRAG_<datum>.md. Beleg ist der Report (wie cve_watch).
    {"name": "setup_pruefung_pc", "plan": "So 07:10 (PC, Windows-Aufgabe)", "kind": "append",
     "path": REPORTS / "setup_pruefung_pc_*.md", "max_h": 8 * 24, "since": "2026-11-15",
     "note": "Wochenpruefung PC-Seite; Bericht SETUP_SPIEGEL/PC_PRUEFUNG_<datum>.md, den setup_aktualitaet "
             "Pruefung 15 liest. Ohne Report > 8 Tage: PC aus oder Aufgabe defekt (Setup PC)"},
    # 2026-12-09 (der Nutzer 20:48 bei Setup PC: „Alle Routinen hier im PC sollen … ihre Ergebnisse auch mitschicken“):
    # Starter task_run_logged.pyw schreibt <skript>_pc_<datum>.md, App-Aufgaben eigene Berichte. Status aus dem
    # Report (WARN/FAIL = failed). max_h 30 bei taeglich, weil der PC nachts aus sein kann. Zustaendig: Setup PC.
    *[{"name": n, "plan": p, "kind": "report_status", "max_h": h, "since": s,
       "note": "PC-Routine (Windows-Aufgabe/App-Aufgabe), Bericht per projects-sync; zustaendig Setup PC"}
      for n, p, h, s in [
          ("backup_prune_pc", "taeglich 03:40 (PC)", 30, "2026-12-10"),
          ("claude_leerlauf_hinweis_pc", "alle 30 min (PC)", 30, "2026-12-09"),
          ("caps_prune_pc", "taeglich (PC)", 30, "2026-12-10"),
          ("gamebot_frame_prune_task_pc", "taeglich (PC)", 30, "2026-12-10"),
          ("memory_outbox_flush_pc", "taeglich (PC)", 30, "2026-12-10"),
          ("backup_claude_config_pc", "taeglich (PC, ClaudeConfigBackup)", 30, "2026-12-09"),
          ("pull_netcup_memory_backup_pc", "taeglich (PC, NetcupMemoryBackupPull)", 30, "2026-12-10"),
          ("pc_aufgaben_bericht", "taeglich 21:00 (PC, PcAufgabenBericht)", 30, "2026-12-09"),
          ("instincts_pc", "woechentlich (PC, InstinctsDecay)", 8 * 24, "2026-12-10"),
          ("hook_health_pc", "woechentlich (PC-App hook-health-weekly-r2)", 8 * 24, "2026-12-10"),
          ("review_learn_pc", "woechentlich (PC-App review-weekly-learn-r2)", 8 * 24, "2026-12-10"),
          ("instructions_drift_pc", "Fr woechentlich (PC-App instructions-drift-check)", 8 * 24, "2026-12-11"),
          ("plugin_hash_snapshot_pc", "monatlich (PC, plugin-hash-check-monthly)", 32 * 24, "2026-12-10"),
      ]],
    # uv_tools: alter Report 01.12. ohne Status-Kopfzeile -> mtime-Beleg statt report_status, sonst Dauer-„Problem“.
    {"name": "uv_tools", "plan": "monatlich (PC-App uv-tools-update)", "kind": "append",
     "path": REPORTS / "uv_tools_*.md", "max_h": 32 * 24, "since": "2026-12-01",
     "note": "PC-App-Aufgabe, Bericht per projects-sync; zustaendig Setup PC"},
    {"name": "audiosetup_sicherung_pc", "plan": "gelegentlich (PC)", "kind": "event_only",
     "path": REPORTS / "audiosetup_sicherung_pc_*.md", "since": "2026-12-09",
     "note": "PC-Routine ohne festen Takt (Setup PC 09.12.), Stille ist normal; zustaendig Audio_Setup/Setup PC"},
]

TIMERS = [
    ("claude-rc-watchdog.timer", "alle 5 min", 1),
    # 2026-11-15 eigener ntfy-Server: holt des Nutzers Antworten (Antwort-Topic) in den Eingang. Ausfall des
    # Servers selbst meldet rc-watchdog (e) als ALARM; hier nur, ob der Abhol-Timer laeuft. Kein MD je Lauf.
    ("ntfy-eigen-antwort.timer", "jede Minute", 1),
    # 2026-12-01 AOS-PA-06: PA-Waechter (healthz, alive.json, Sicherungsalter, letzte Probe), meldet bei Zustandswechsel.
    ("personal-agent-watch.timer", "alle 5 min", 1),
    # 2026-11-17 (K18-Fix): holt vorgemerkte Postfach-Weckrufe fuer gesperrte/nicht erreichte Rollen nach.
    # Nachgetragen 25.11., gefunden von routine_selbstpruefung (P1).
    ("postfach-wecken.timer", "alle 5 min", 1),
    # 2026-12-01 MB246b (der Nutzer 07:41): Weckruf 05:02 an Setup Server, session_anstoss.sh skills --text-datei
    # ~/.claude/anstoss/weckruf_0502.txt via routine_wrap zentrale_weckruf --quiet-ok (Log session_anstoss.log).
    # Bis zum ersten Lauf 02.12. 05:02 meldet der Audit "kein LastTrigger"; das ist erwartet.
    ("zentrale-weckruf.timer", "taeglich 05:02", 30),
    # 2026-12-08 Auto-Reboot (der Nutzer 13:06): neustart_wartung.py pruefen, 5 min nach jedem Boot (OnBootSec).
    # Report neustart_pruefung_<datum>.md (OK/FAIL), Fehler zusaetzlich als ALARM "Neustart-Pruefung: ...".
    # Laeuft nur nach einem Boot; 90 Tage ohne Lauf heisst: kein Neustart seit 90 Tagen (Kernel-Updates offen?).
    ("neustart-pruefung.timer", "nach jedem Boot +5 min", 24 * 90),
    # 2026-11-12 (FritzBox-Session, der Nutzer richtete ihn per sudo ein): löst den wg0-Endpoint der
    # FRITZ!Box neu auf, sonst stirbt der Tunnel bei jeder neuen Box-IP (wz netcup-infra/…-7dfe).
    ("wg-reresolve-dns@wg0.timer", "alle 2 min", 1, "system"),
    # 2026-08-25 nachgetragen: beide liefen seit Tagen, standen aber in keiner
    # Registrierung — gefunden von routine_selbstpruefung.py beim ersten Lauf.
    # Genau der Fall, den sie abdecken soll: eine Routine, die niemandem fehlt.
    ("host-memory-watch.timer", "alle 10 min", 1),
    # 2026-12-04 (der Nutzer 14:13 „CPU-Verlauf ab jetzt herstellen“): host_cpu_watch.py messen, eine JSONL-Zeile
    # je Minute nach ~/.claude/logs/host-cpu/, 35 Tage. Kein MD je Lauf; Wochenbericht host_leistung (Cron).
    ("host-cpu-watch.timer", "jede Minute", 1),
    ("mcp-memory-watch.timer", "alle 10 min", 1),
    ("claude-autoupdate.timer", "taeglich 04:30", 30),
    # mcp-memory-purge.timer: seit 2026-10-21 in RETIRED (E1/S4).
    ("routine-report.timer", "taeglich 08:15", 30),
    # 2026-10-22 wissen-mcp (Chat-Apps): Uebernahme-Pruefung des Eingangs, schreibt wissen_eingang_<datum>.md
    ("wissen-mcp-eingang.timer", "taeglich 07:40", 30),
    # 2026-10-01 auf Meldung der Discord_Bots-Session (der Nutzer-Entscheid 29.09.): System-Timer,
    # nicht --user. Skript /usr/local/sbin/weekly-apt-upgrade schreibt den Report selbst.
    ("weekly-apt-upgrade.timer", "Mo 05:00", 8 * 24, "system"),
    # 2026-11-20 Trading Kohorte D (Trading-Server, MB9): stuendliche Timer. Der Report-Timer schreibt den
    # Tagesbericht des Vortags einmal als trading_intraday ueber routine_md.sh, WARN/FAIL sofort. Bis zum
    # ersten Lauf (22:17/22:25/22:40) meldet der Audit "kein LastTrigger"; das ist erwartet.
    ("trading-intraday-report.timer", "stuendlich :40", 2),
    ("trading-intraday-rescue.timer", "stuendlich :17", 2),
    ("trading-intraday-dashboard.timer", "stuendlich :25", 2),
]

# Stillgelegt: keine Faelligkeitspruefung, nur Nachweis im MD-Digest.
# Rueckweg je Eintrag: Zeile in CRON_ROUTINES bzw. TIMERS zurueck (Fassung im .bak.pre-e1.*).
RETIRED = [
    {"name": "blackweek_deals", "plan": "stuendlich :05 bis 30.11.2026", "since": "2026-12-01",
     "note": "befristet (der Nutzer 25.11. 07:50 an Allgemein-Server); Cron-Zeile ist weg (crontab 01.12. geprueft), "
             "Eintrag am 01.12. hierher verschoben"},
    {"name": "graphify_doku_staleness", "plan": "Mo 07:45", "since": "2026-11-12",
     "note": "der Nutzer-Ja 12.11.: Graph stillgelegt (bildet nur Skills_&_Co-Doku ab, wird nicht genutzt; "
             "Verknüpfung gehört in wz). crontab-Zeile entfernt (Backup ~/.claude/state/crontab.bak.pre-graphify-aus.*)"},
    {"name": "therme_deal_check", "plan": "taeglich 09:00", "since": "2026-10-27",
     "note": "der Nutzer-Ja 27.10.: Tiefensuche ohne kaufbare Aktion fuer 15.11., Aldi kam 2026 nur im Mai; "
             "crontab-Zeile entfernt (Backup ~/general/routinen/crontab.bak.pre-therme-aus.*), Skript bleibt"},
    {"name": "memory_consolidate", "plan": "taeglich 02:30", "since": "2026-10-21",
     "note": "E1/S3 (der Nutzer-Freigabe Sofort-Paket): MCP_CONSOLIDATION_ENABLED=false, "
             "crontab Z. 46 auskommentiert. Grund: 27x Timeout, +605k Kanten im Oktober"},
    {"name": "mcp-memory-purge.timer", "plan": "taeglich 03:40", "since": "2026-10-21",
     "note": "E1/S4: Timer disable --now, mcp_memory_purge.py bleibt. Grund: Purge loeschte "
             "jede Nacht endgueltig (19./20.10.: 2 und 5). Rueckweg: enable --now"},
]

REPORT_STATUS_RE = re.compile(r"\*\*Status:\*\*\s*([A-Za-z]+)")


def mtime(p: Path):
    # Glob im Dateinamen (z. B. trading_crypto_*.md): juengster Treffer zaehlt.
    if "*" in p.name:
        hits = [m for m in (mtime(q) for q in p.parent.glob(p.name)) if m]
        return max(hits) if hits else None
    try:
        return datetime.fromtimestamp(p.stat().st_mtime, timezone.utc)
    except OSError:
        return None


def age_str(dt: datetime) -> str:
    h = (NOW - dt).total_seconds() / 3600
    return f"{h:.0f}h" if h < 48 else f"{h / 24:.1f}d"


def _show(unit: str, prop: str, scope: str = "user") -> str:
    # Unter cron fehlt XDG_RUNTIME_DIR; `systemctl --user` scheitert dann mit "Failed to connect to bus" und liefert
    # nichts. Folge am 14.11.: 6 Fehlalarme "kein LastTrigger" im Projekt-Kompass, obwohl alle Timer liefen.
    env = dict(os.environ)
    env.setdefault("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}")
    try:
        return subprocess.run(
            ["systemctl"] + (["--user"] if scope == "user" else []) + ["show", unit, "-p", prop, "--value"],
            capture_output=True, text=True, timeout=10, env=env).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def _parse_ts(out: str):
    if not out or out in ("0", "n/a"):
        return None
    for fmt in ("%a %Y-%m-%d %H:%M:%S %Z", "%a %Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(out, fmt).astimezone(timezone.utc)
        except ValueError:
            continue
    return None


def timer_last(unit: str, scope: str = "user"):
    """LastTriggerUSec eines systemd-user-Timers — harter Beleg, keine Heuristik.

    Fallback (2026-09-29): Nach Reboot/daemon-reload ist LastTriggerUSec bei nicht-persistenten
    Timern zeitweise leer, obwohl der Dienst regelmaessig lief. Folge war ein Fehlalarm
    "nie ausgeloest?" fuer claude-rc-watchdog + mcp-memory-watch, waehrend das Journal
    Laeufe alle 5 min zeigte. Dann zaehlt der letzte Start des ausgeloesten Dienstes.
    """
    last = _parse_ts(_show(unit, "LastTriggerUSec", scope))
    if last is not None:
        return last
    service = _show(unit, "Unit", scope) or unit.replace(".timer", ".service")
    return _parse_ts(_show(service, "ExecMainStartTimestamp", scope))


def latest_report(name: str):
    """Juengster eigener Report `<name>_<YYYY-MM-DD>.md` -> (Pfad, mtime, Status) oder None.

    Exakter Namensabgleich, damit `foo` nicht die Reports von `foo_bar` erbt.
    """
    pat = re.compile(re.escape(name) + r"_\d{4}-\d{2}-\d{2}\.md$")
    hits = []
    for p in REPORTS.glob(f"{name}_*.md"):
        if pat.fullmatch(p.name):
            m = mtime(p)
            if m:
                hits.append((m, p))
    if not hits:
        return None
    m, p = max(hits)
    status = "?"
    try:
        found = REPORT_STATUS_RE.search(p.read_text(encoding="utf-8", errors="replace")[:2000])
        if found:
            status = found.group(1).upper()
    except OSError:
        pass
    return p, m, status


def dir_oldest(path: Path, pattern: str):
    """(Anzahl, aelteste mtime) der Dateien im Verzeichnis; None, wenn es fehlt."""
    if not path.is_dir():
        return None
    times = [m for m in (mtime(q) for q in path.glob(pattern) if q.is_file()) if m]
    return len(times), (min(times) if times else None)


def audit() -> dict:
    ok, overdue, pending, event_only, problems = [], [], [], [], []
    failed = []   # report_status WARN/FAIL, dir_age zu alt (E1/S6)

    for r in CRON_ROUTINES:
        # Befristete Routine nach Ablauf nicht mehr pruefen (Cron-Zeile dann entfernen).
        if r.get("until") and NOW.date().isoformat() > r["until"]:
            continue
        if r["kind"] == "report_status":
            rep = latest_report(r["name"])
            if rep is None:
                since = r.get("since")
                pending.append((r["name"], r["plan"],
                                f"eingerichtet {since}, erster Report steht aus" if since
                                else "kein Report — nie gelaufen?"))
            elif rep[2] != "OK":
                failed.append((r["name"], r["plan"],
                               f"letzter Report {rep[2]} ({rep[0].name}, vor {age_str(rep[1])})"))
            elif (NOW - rep[1]) > timedelta(hours=r["max_h"]):
                overdue.append((r["name"], r["plan"], age_str(rep[1])))
            else:
                ok.append((r["name"], r["plan"], age_str(rep[1])))
            continue
        if r["kind"] == "dir_age":
            res = dir_oldest(r["path"], r.get("glob", "*"))
            if res is None:
                ok.append((r["name"], r["plan"], "Verzeichnis fehlt (nichts gepuffert)"))
            elif res[1] is None:
                ok.append((r["name"], r["plan"], "leer"))
            elif (NOW - res[1]) > timedelta(hours=r["max_h"]):
                failed.append((r["name"], r["plan"],
                               f"{res[0]} Datei(en) in {r['path'].name}/, aelteste {age_str(res[1])} "
                               f"(Grenze {r['max_h']}h)"))
            else:
                ok.append((r["name"], r["plan"], f"{res[0]} Datei(en), aelteste {age_str(res[1])}"))
            continue
        last = mtime(r["path"])
        if r["kind"] == "event_only":
            event_only.append((r["name"], r["plan"], r.get("note", ""),
                               age_str(last) if last else "nie"))
            continue
        if last is None:
            # Noch nie gelaufen: bei frisch eingerichteten Routinen normal.
            since = r.get("since")
            pending.append((r["name"], r["plan"],
                            f"eingerichtet {since}, erster Lauf steht aus" if since
                            else "Log fehlt — nie gelaufen?"))
            continue
        if (NOW - last) > timedelta(hours=r["max_h"]):
            overdue.append((r["name"], r["plan"], age_str(last)))
        else:
            ok.append((r["name"], r["plan"], age_str(last)))

    for unit, plan, max_h, *scope in TIMERS:
        last = timer_last(unit, scope[0] if scope else "user")
        if last is None:
            problems.append((unit, plan, "kein LastTrigger — nie ausgeloest?"))
        elif (NOW - last) > timedelta(hours=max_h):
            overdue.append((unit, plan, age_str(last)))
        else:
            ok.append((unit, plan, age_str(last)))

    return {"ok": ok, "overdue": overdue, "pending": pending,
            "event_only": event_only, "problems": problems, "failed": failed,
            "retired": [(r["name"], r["plan"], f"seit {r['since']} — {r['note']}") for r in RETIRED]}


def new_reports() -> list[Path]:
    """Report-MDs, die seit dem letzten Audit dazugekommen sind."""
    if not REPORTS.is_dir():
        return []
    try:
        seen = set(json.loads(STATE.read_text()).get("seen", []))
    except Exception:
        seen = set()
    found = sorted(p for p in REPORTS.glob("*.md") if p.name not in seen)
    return found


def mark_seen(paths: list[Path]) -> None:
    try:
        seen = set(json.loads(STATE.read_text()).get("seen", []))
    except Exception:
        seen = set()
    seen.update(p.name for p in paths)
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps({"seen": sorted(seen)}, indent=1))


def needs_from(paths: list[Path]) -> list[str]:
    """`## BRAUCHT`-Abschnitte einsammeln — das ist der Teil, der der Nutzer betrifft."""
    out = []
    for p in paths:
        try:
            lines = p.read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
        grab = False
        for ln in lines:
            if ln.strip().lower().startswith("## braucht"):
                grab = True
                continue
            if grab and ln.startswith("## "):
                break
            # Code-Zaun ueberspringen: steht der BRAUCHT-Abschnitt in der zitierten
            # Ausgabe (exposure_watch), kam sonst "```" als Bedarf an.
            if grab and ln.strip() and not ln.strip().startswith("```") \
                    and not ln.strip().lower().startswith("_(nichts"):
                out.append(f"{p.stem}: {ln.strip().lstrip('-* ')}")
    return out


def safety_flags() -> list[str]:
    """Sicherheitsnetze, die still ausfallen, wenn eine Datei fehlt.

    Anlass 2026-08-14: `context_threshold_warning.py` hat als erste Zeile ein Gate auf
    ~/.claude/flags/auto_compact_enforce.flag. Die Datei fehlte auf netcup — der Hook
    stieg damit bei JEDEM Prompt sofort aus. Ergebnis: eine Session lief auf 92% ohne
    eine einzige Warnung, seit dem 02.08. Solche Kill-Switch-Dateien synchronisieren
    bewusst nicht (.stignore Zeile 31: /flags), also muss ihr Fehlen auffallen.
    """
    out = []
    flag = Path.home() / ".claude" / "flags" / "auto_compact_enforce.flag"
    if not flag.exists():
        out.append("Context-Warnung AUS — ~/.claude/flags/auto_compact_enforce.flag fehlt "
                   "(Hook beendet sich sofort, keine Compact-Warnung in KEINER Session). "
                   "Fix: touch ~/.claude/flags/auto_compact_enforce.flag")
    return out


def main() -> int:
    if "--mark-seen-only" in sys.argv:
        # Billiger Pfad fuer den SessionStart-Hook: nur die Report-Liste als
        # gesehen vermerken, ohne die systemctl-Abfragen des vollen Audits.
        # Getrennt vom `--mark-seen`-Flag, weil der Hook erst markieren darf,
        # NACHDEM er den Digest ausgegeben hat — sonst verbraucht eine Session,
        # die den Text nie zu sehen bekommt, ihn trotzdem.
        mark_seen(new_reports())
        return 0

    res = audit()
    fresh = new_reports()
    needs = needs_from(fresh)
    flags = safety_flags()

    lines = []
    if flags:
        lines.append("SICHERHEITSNETZ:")
        lines += [f"  ! {f}" for f in flags]
    bad = res["overdue"] + res["problems"]
    if bad or res["failed"]:
        lines.append(f"ROUTINEN: {len(bad) + len(res['failed'])} auffaellig")
        for n, plan, info in bad:
            lines.append(f"  UEBERFAELLIG {n} ({plan}) — letzter Lauf {info}")
        # Wortlaut "Problem" haelt routine_digest.py fuer meldenswert (Schluesselwortliste dort).
        for n, plan, info in res["failed"]:
            lines.append(f"  Problem    {n} ({plan}) — {info}")
    else:
        lines.append(f"ROUTINEN: alle planmaessig ({len(res['ok'])} geprueft)")
    for n, plan, info in res["pending"]:
        lines.append(f"  WARTET     {n} ({plan}) — {info}")
    if fresh:
        lines.append(f"NEUE REPORTS: {len(fresh)} — " + ", ".join(p.name for p in fresh))
    if needs:
        lines.append("BRAUCHT MARCO:")
        lines += [f"  - {n}" for n in needs]

    print("\n".join(lines))

    if "--write-md" in sys.argv:
        REPORTS.mkdir(parents=True, exist_ok=True)
        md = REPORTS / f"AUDIT_{NOW.astimezone().strftime('%Y-%m-%d')}.md"
        body = [f"# Routine-Audit — {NOW.astimezone().strftime('%Y-%m-%d %H:%M')}", ""]
        for title, rows in (("Planmaessig", res["ok"]), ("Ueberfaellig", res["overdue"]),
                            ("Fehlschlag laut Beleg (Report-Status/Verzeichnisalter)", res["failed"]),
                            ("Wartet auf ersten Lauf", res["pending"]),
                            ("Problem", res["problems"]),
                            ("Stillgelegt (retired)", res["retired"])):
            if rows:
                body.append(f"## {title}")
                body += [f"- **{a}** ({b}) — {c}" for a, b, c in rows]
                body.append("")
        if res["event_only"]:
            body.append("## Event-only (Stille = gesund, kein Alarm)")
            body += [f"- **{a}** ({b}) — {d} seit letztem Ereignis · {c}"
                     for a, b, c, d in res["event_only"]]
        md.write_text("\n".join(body) + "\n", encoding="utf-8")
        print(f"\ngeschrieben: {md}")

    if "--mark-seen" in sys.argv:
        mark_seen(fresh)
    return 0


if __name__ == "__main__":
    sys.exit(main())
