#!/usr/bin/env python3
"""sprache_waechter.py — Stop-Hook: blockt eine überwiegend englische Schlussantwort einmal.

Anlass (der Nutzer 08.12.2026 17:10, Setup PC): „Hier auf PC scheint die Wirkung der Umstellung auf rein Deutsch nicht
gewirkt zu haben, weil die Systemdiagnose-Session trotzdem wieder auf Englisch antwortet.“

Befund 08.12.: `"language": "german"` steht seit 12:33 in der PC-settings.json, und System Diagnose lief nach einem
Neustart um 16:57 mit dieser Einstellung. Trotzdem waren nach dem Auto-Compact um 16:07 sieben von 27 Antworten nach
Werkzeugaufrufen englisch, alle in System Diagnose; vor dem Compact war es eine von 197. Die Einstellung ist nur eine
Zeile im Systemprompt und hält die Sprache nach Werkzeugaufrufen und Compacts nicht zuverlässig.

Der Hook liest die letzte Antwort. Ist sie klar englisch (viele englische, kaum deutsche Funktionswörter, Code und
Zitate herausgerechnet), blockt er das Zugende EINMAL mit der Bitte, die Antwort auf Deutsch neu zu schreiben.
Nie bei stop_hook_active. Schreibt der Nutzer selbst englisch, schweigt der Hook.
Treffer: ~/.claude/logs/sprache_waechter.jsonl. Aus: touch ~/.claude/flags/sprache_waechter.off
"""
import json
import re
import sys
import time
from pathlib import Path

H = Path.home()
FLAG_OFF = H / ".claude/flags/sprache_waechter.off"
LOG = H / ".claude/logs/sprache_waechter.jsonl"

DE = re.compile(r"\b(und|der|die|das|ist|nicht|ich|du|mit|für|auf|noch|jetzt|ein|eine|den|dem|des|sind|wird|"
                r"auch|oder|wenn|dann|bei|von|zu|im|es|sie|wir|hat|habe|kein|keine)\b", re.I)
EN = re.compile(r"\b(the|and|is|not|you|with|for|on|now|this|your|have|are|will|it|to|of|that|was|be|"
                r"has|i'm|i've|it's|don't|can|which|been|from|there|only|still|after)\b", re.I)
MIN_EN = 12          # unter dieser Menge englischer Funktionswörter wird nicht geurteilt
FAKTOR = 2.0         # englisch muss mindestens doppelt so stark sein wie deutsch

ENTFERNEN = [
    re.compile(r"```.*?```", re.S),                 # Codeblöcke
    re.compile(r"`[^`\n]*`"),                       # Inline-Code
    re.compile(r"„[^“\n]*“|\"[^\"\n]*\"|»[^«\n]*«"),  # Zitate (Fehlermeldungen, Fremdtext)
    re.compile(r"\]\([^)]*\)"),                     # Linkziele
    re.compile(r"https?://\S+"),
    re.compile(r"^\s*>.*$", re.M),                  # Zitatblöcke
]


def _text(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text")
    return ""


def _zeilen(data: dict) -> list[str]:
    tp = data.get("transcript_path")
    if not tp:
        return []
    try:
        with open(tp, "rb") as fh:
            fh.seek(0, 2)
            groesse = fh.tell()
            fh.seek(max(0, groesse - 2_000_000))
            return fh.read().decode("utf-8", errors="replace").splitlines()[-600:]
    except OSError:
        return []


def letzte_antwort_und_frage(data: dict) -> tuple[str, str]:
    """Letzte Antwort (Text) und letzte echte Nutzernachricht davor."""
    antwort = data.get("last_assistant_message") if isinstance(data.get("last_assistant_message"), str) else ""
    frage = ""
    for z in reversed(_zeilen(data)):
        try:
            e = json.loads(z)
        except ValueError:
            continue
        inhalt = (e.get("message") or {}).get("content")
        if e.get("type") == "assistant" and not antwort:
            antwort = _text(inhalt)
        elif e.get("type") == "user" and isinstance(inhalt, str):
            frage = inhalt
            break
    return antwort or "", frage


def zaehlen(text: str) -> tuple[int, int]:
    for rx in ENTFERNEN:
        text = rx.sub(" ", text)
    return len(EN.findall(text)), len(DE.findall(text))


def ist_englisch(text: str) -> bool:
    en, de = zaehlen(text)
    # Kurze Antworten ganz ohne deutsches Funktionswort zählen schon ab 8 (Abgleich 08.12.: zwei solche waren englisch).
    return (en >= MIN_EN and en >= FAKTOR * max(de, 1)) or (en >= 8 and de == 0)


def nutzer_schreibt_englisch(frage: str) -> bool:
    if "<cross-session-message" in frage or frage.startswith("Stop hook feedback"):
        return False
    en, de = zaehlen(frage)
    return en >= 4 and en > de


def main() -> None:
    try:
        data = json.load(sys.stdin)
    except Exception:  # noqa: BLE001
        return
    if not isinstance(data, dict) or data.get("stop_hook_active") or FLAG_OFF.exists():
        return
    antwort, frage = letzte_antwort_und_frage(data)
    if not antwort.strip() or not ist_englisch(antwort) or nutzer_schreibt_englisch(frage):
        return
    en, de = zaehlen(antwort)
    try:
        LOG.parent.mkdir(parents=True, exist_ok=True)
        with LOG.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "cwd": data.get("cwd"),
                                 "en": en, "de": de, "anfang": antwort.strip()[:80]}, ensure_ascii=False) + "\n")
    except OSError:
        pass
    print(json.dumps({"decision": "block", "reason": (
        "[SPRACHE] Deine letzte Antwort war englisch. der Nutzer liest Deutsch, die Antwortsprache ist Deutsch "
        "(settings.json: language german). Schreib dieselbe Antwort jetzt vollständig auf Deutsch neu, ohne neuen "
        "Werkzeugaufruf, und antworte ab jetzt auf Deutsch, auch nach Werkzeugaufrufen und nach einem Compact. "
        "Fachbegriffe, Code und Zitate bleiben wie sie sind.")}, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa: BLE001 — Hook ist best-effort
        pass
    sys.exit(0)
