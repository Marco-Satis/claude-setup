#!/usr/bin/env python3
"""Sichert vor jedem /clear eine kompakte Mitschrift (der Nutzer 09.12.2026 23:42).

SessionEnd (reason=clear): schreibt des Nutzers Nachrichten, die Abschlussantworten und die geänderten Dateien nach
~/.claude/state/clear_sicherung/<projekt>/<zeit>_<session>.md, höchstens TAGE Tage alt.
SessionStart (source=clear): nennt der neuen Unterhaltung den Pfad. Best effort, Exit immer 0.
"""
import json
import re
import sys
import time
from pathlib import Path

HOME = Path.home()
ZIEL = HOME / ".claude" / "state" / "clear_sicherung"
TAGE = 90                # transcripts stay the full source, this is the quick lookup
MAX_ANTWORT = 1500       # characters per final answer, keeps the file readable
MARKEN = ("<system-reminder", "<task-notification", "<cross-session-message", "<agent-message",
          "[Request interrupted", "<local-command", "<command-", "This session is being continued")


def schwaerzen(text):
    try:
        muster = json.loads((HOME / ".claude" / "scripts" / "secret_patterns.json").read_text("utf-8"))["patterns"]
        for m in muster:
            text = re.sub(m["regex"], "[GESCHWÄRZT]", text)
    except Exception:
        return "[Inhalt ausgelassen: Secret-Muster nicht ladbar]"
    return text


def texte(content):
    if isinstance(content, str):
        return content
    return "\n".join(b.get("text", "") for b in content or [] if isinstance(b, dict) and b.get("type") == "text")


def auswerten(transcript):
    bloecke, dateien, antwort = [], [], ""
    with open(transcript, encoding="utf-8", errors="replace") as fh:
        for zeile in fh:
            try:
                e = json.loads(zeile)
            except ValueError:
                continue
            if e.get("isSidechain") or e.get("isMeta"):
                continue
            content = (e.get("message") or {}).get("content")
            if e.get("type") == "assistant":
                antwort = texte(content).strip() or antwort
                for b in content if isinstance(content, list) else []:
                    if b.get("type") == "tool_use" and b.get("name") in ("Edit", "Write", "NotebookEdit"):
                        pfad = (b.get("input") or {}).get("file_path")
                        if pfad and pfad not in dateien:
                            dateien.append(pfad)
            elif e.get("type") == "user" and not e.get("isCompactSummary"):
                text = texte(content).strip()
                if not text or text.startswith(MARKEN):
                    continue
                if antwort:
                    bloecke.append("**Claude:** " + antwort[:MAX_ANTWORT])
                    antwort = ""
                bloecke.append(f"### der Nutzer {e.get('timestamp', '')[:16]} UTC\n{text}")
    if antwort:
        bloecke.append("**Claude:** " + antwort[:MAX_ANTWORT])
    return bloecke, dateien


def aufraeumen():
    grenze = time.time() - TAGE * 86400
    for alt in ZIEL.glob("*/*.md"):
        if alt.stat().st_mtime < grenze:
            alt.unlink()


def main():
    data = json.load(sys.stdin)
    transcript = Path(data.get("transcript_path") or "")
    ordner = ZIEL / (transcript.parent.name or "unbekannt")
    ereignis = data.get("hook_event_name")
    if ereignis == "SessionEnd" and data.get("reason") == "clear" and transcript.is_file():
        bloecke, dateien = auswerten(transcript)
        ordner.mkdir(parents=True, exist_ok=True)
        ziel = ordner / f"{time.strftime('%Y-%m-%d_%H%M%S')}_{str(data.get('session_id', ''))[:8]}.md"
        kopf = [f"# Sicherung vor /clear am {time.strftime('%d.%m.%Y %H:%M')}",
                f"Vollständiger Verlauf: `{transcript}`",
                "## Geänderte Dateien", "\n".join(f"- {d}" for d in dateien) or "- keine", "## Verlauf"]
        ziel.write_text(schwaerzen("\n\n".join(kopf + bloecke)) + "\n", encoding="utf-8")
        ziel.chmod(0o600)
        aufraeumen()
    elif ereignis == "SessionStart" and data.get("source") == "clear":
        vorhanden = sorted(ordner.glob("*.md"))
        if vorhanden:
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext":
                  f"[CLEAR-SICHERUNG] Die Unterhaltung vor dem /clear liegt in {vorhanden[-1]} (ältere im selben "
                  "Ordner). Bei Bezug auf Früheres dort nachlesen, dazu PROGRESS.md und den Nexus-Speicher."}}))


if __name__ == "__main__":
    try:
        main()
    except Exception as fehler:  # a backup hook must never break the session
        print(f"clear_sicherung: {type(fehler).__name__}: {fehler}", file=sys.stderr)
    sys.exit(0)
