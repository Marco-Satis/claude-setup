#!/usr/bin/env python3
"""Statusmodus: Liest der Nutzer nicht mit, geben die Sessions nur noch Statuszeilen aus.

der Nutzer 09.12.2026 23:30: „Nachtmodus … dass die Sessions keine großen Ausgaben mehr schicken, sondern nur
Statuszeilen … mit unserem Abwesenheitshook verbinden … dadurch auch automatisch Token sparen.“

Kein eigener Hook-Eintrag: zeit_kontext.py (UserPromptSubmit) ruft merken()/fuer_prompt(), review_reminder.py
(PostToolUse Edit|Write) ruft fuer_werkzeug() für lange Läufe ohne neue Eingabe, empfang_erinnerung.py schweigt.
Abwesend = seit 10 min keine Nachricht von der Nutzer in irgendeiner Session (netcup und PC, je Host eine Datei
state/zeit/_marco_<host>.ts). Einmal-Läufe (claude -p) bekommen den Hinweis nie, damit ihre Berichte vollständig
bleiben: Er gilt nur für Sessions, die schon eine zweite Eingabe oder eine Session-Nachricht gesehen haben.
Aus: touch ~/.claude/flags/statusmodus.off
"""
import glob
import hashlib
import os
import re
import socket
import time

BASIS = os.environ.get("STATUSMODUS_BASIS") or os.path.expanduser("~/.claude")
STATE = os.path.join(BASIS, "state", "zeit")
FLAG_OFF = os.path.join(BASIS, "flags", "statusmodus.off")
SCHWELLE = 10 * 60  # wie Push und Sammelmodus
LOOP_MIN_ZEICHEN = 60  # kürzere Wiederholungen („ja“) tippt der Nutzer selbst


def _pfad(data, endung):
    sid = "".join(c for c in str(data.get("session_id", "")) if c.isalnum() or c == "-")[:64] or "ohne-id"
    return os.path.join(STATE, sid + endung)


def _schreibe(pfad, text):
    os.makedirs(STATE, exist_ok=True)
    with open(pfad + ".tmp", "w") as f:
        f.write(text)
    os.replace(pfad + ".tmp", pfad)


def merken(data, von_session, jetzt=None):
    """Vor dem Schreiben von <sid>.ts aufrufen. -> True, wenn die Eingabe nicht von der Nutzer kommt."""
    jetzt = jetzt or time.time()
    try:
        if von_session:
            _schreibe(_pfad(data, ".i"), "1")
            return True
        prompt = str(data.get("prompt", ""))
        h = hashlib.sha1(prompt.encode("utf-8", "ignore")).hexdigest()
        try:
            with open(_pfad(data, ".h")) as f:
                alt = f.read()
        except OSError:
            alt = ""
        _schreibe(_pfad(data, ".h"), h)
        if h == alt and len(prompt) >= LOOP_MIN_ZEICHEN:  # /loop und geplante Weckrufe wiederholen sich wörtlich
            _schreibe(_pfad(data, ".i"), "1")
            return True
        if os.path.exists(_pfad(data, ".ts")):  # erst die zweite Eingabe belegt eine echte Session
            _schreibe(_pfad(data, ".i"), "1")
            host = re.sub(r"[^A-Za-z0-9-]", "", socket.gethostname())[:40] or "host"
            _schreibe(os.path.join(STATE, f"_marco_{host}.ts"), str(int(jetzt)))
    except OSError:
        pass
    return False


def abwesend_seit(jetzt=None):
    """Sekunden seit des Nutzers letzter Nachricht, falls er als abwesend gilt, sonst None."""
    if os.path.exists(FLAG_OFF):
        return None
    zeiten = []
    for p in glob.glob(os.path.join(STATE, "_marco_*.ts")):
        try:
            with open(p) as f:
                zeiten.append(float(f.read().strip()))
        except (OSError, ValueError):
            pass
    if not zeiten:
        return None
    sek = (jetzt or time.time()) - max(zeiten)
    return sek if sek >= SCHWELLE else None


def hinweis(sek):
    m = int(sek // 60)
    seit = f"{m} min" if m < 60 else f"{m // 60} h {m % 60} min"
    return (f"[STATUSMODUS] der Nutzer liest seit {seit} nicht mit. Spare Ausgabe: keine Zwischenkommentare, Tabellen "
            "oder Zusammenfassungen im Chat, am Zugende genau eine Statuszeile (fertig · offen · gebraucht); "
            "Details gehören in PROGRESS bzw. Dateien. SendMessage nur bei Problem, Abschluss oder Frage: keine "
            "Quittungen, kein erneutes Senden. Neue Subagents nur, wenn es ohne nicht geht. Eine offene Frage "
            "von der Nutzer an dich beantwortest du trotzdem normal.")


def fuer_prompt(automatisch, jetzt=None):
    sek = abwesend_seit(jetzt) if automatisch else None
    return hinweis(sek) if sek else ""


def fuer_werkzeug(data, jetzt=None):
    """Einmal je Abwesenheit und Session; nie in Subagents, nie in Einmal-Läufen."""
    try:
        if data.get("agent_id") or not os.path.exists(_pfad(data, ".i")):
            return ""
        sek = abwesend_seit(jetzt)
        if not sek:
            return ""
        marke = str(int(((jetzt or time.time()) - sek) // 1))
        try:
            with open(_pfad(data, ".g")) as f:
                if f.read() == marke:
                    return ""
        except OSError:
            pass
        _schreibe(_pfad(data, ".g"), marke)
        return hinweis(sek)
    except OSError:
        return ""
