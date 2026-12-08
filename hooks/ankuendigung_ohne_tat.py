#!/usr/bin/env python3
"""ankuendigung_ohne_tat.py — Stop-Hook (der Nutzer 05.12.2026 16:28 über Audio_Setup: „wieso aktuell gerne die Sessions nicht
mehr weiterarbeiten, sondern wieder aufhören … Ursache finden und das beheben“).

Befund: Eine Session arbeitet nur innerhalb eines Zugs. Endet der Zug mit einer Ankündigung („ich werte jetzt aus“,
„rechne jetzt“, „melde mich, sobald …“) ohne dass ein Werkzeug läuft, weckt sie nichts mehr; mit `nohup … &` gestartete
Prozesse lösen keine Benachrichtigung aus. Audio_Setup 04./05.12.: dreimal Stunden ohne Fortschritt.

Der Hook liest den letzten Absatz der letzten Antwort. Klingt er nach angekündigter, nicht begonnener Arbeit und
nennt er keinen Wecker (Hintergrund-Task, Monitor, Termin, Frage an der Nutzer), blockt er das Zugende EINMAL mit dem
Hinweis, die Arbeit jetzt zu starten oder ausdrücklich als offen zu kennzeichnen. Nie bei stop_hook_active.
Treffer: ~/.claude/logs/ankuendigung_ohne_tat.jsonl. Aus: touch ~/.claude/flags/ankuendigung_ohne_tat.off
"""
import json
import re
import sys
import time
from pathlib import Path

H = Path.home()
FLAG_OFF = H / ".claude/flags/ankuendigung_ohne_tat.off"
LOG = H / ".claude/logs/ankuendigung_ohne_tat.jsonl"

VERBEN = (r"werte|rechne|starte|prüfe|pruefe|baue|teste|messe|analysiere|schreibe|lese|hole|kümmere|kuemmere|"
          r"mache|erstelle|rendere|vergleiche|suche|lade|installiere|setze|trage|schicke|sende|fange|beginne")
ANKUENDIGUNG = [
    re.compile(rf"\bich ({VERBEN})\b[^.\n?]{{0,80}}\b(jetzt|gleich|sofort|als nächstes|als naechstes|nun|direkt)\b", re.I),
    re.compile(rf"\b(jetzt|gleich|sofort|als nächstes|als naechstes|vorher|danach|anschließend|anschliessend) ({VERBEN})\b ich\b", re.I),
    re.compile(r"\bich (werde|will)\b[^.\n?]{0,40}\b(jetzt|gleich|sofort|als nächstes|als naechstes|danach)\b", re.I),
    re.compile(r"\b(ich melde mich|melde mich)\b[^.\n?]{0,60}\b(wenn|sobald|danach|gleich|nach)\b", re.I),
    re.compile(r"\b(rechnet|läuft|laeuft) jetzt\b", re.I),
]
# Ein Wecker oder eine bewusste Übergabe ist genannt: dann ist das Zugende in Ordnung.
WECKER = re.compile(
    r"im hintergrund|hintergrund-agent|run_in_background|monitor|benachrichtig|melden sich, wenn|meldet sich, wenn|task-notification|wakeup|weckruf|timer|cron|"
    r"nach dem reset|dienstag|morgen|wochenende|wenn du|sobald du|deine antwort|dein ja|freigabe|"
    r"offen:|bleibt offen|wartet auf|warte auf|\?\s*$", re.I)


def _text(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text")
    return ""


def letzte_antwort(data: dict) -> str:
    t = data.get("last_assistant_message")
    if isinstance(t, str) and t.strip():
        return t
    tp = data.get("transcript_path")
    if not tp:
        return ""
    try:
        zeilen = Path(tp).read_text(encoding="utf-8", errors="replace").splitlines()[-400:]
    except OSError:
        return ""
    for z in reversed(zeilen):
        try:
            e = json.loads(z)
        except ValueError:
            continue
        if e.get("type") == "user" and not isinstance((e.get("message") or {}).get("content"), list):
            return ""          # echte Nutzernachricht ohne Antwort danach
        if e.get("type") == "assistant":
            txt = _text((e.get("message") or {}).get("content"))
            if txt.strip():
                return txt
    return ""


def befund(text: str) -> str | None:
    absaetze = [a.strip() for a in re.split(r"\n\s*\n", text.strip()) if a.strip()]
    if not absaetze:
        return None
    letzter = absaetze[-1][-500:]
    if WECKER.search(letzter):
        return None
    for rx in ANKUENDIGUNG:
        m = rx.search(letzter)
        if m:
            return m.group(0)
    return None


def main() -> None:
    try:
        data = json.load(sys.stdin)
    except Exception:  # noqa: BLE001
        return
    if not isinstance(data, dict) or data.get("stop_hook_active") or FLAG_OFF.exists():
        return
    treffer = befund(letzte_antwort(data))
    if not treffer:
        return
    try:
        LOG.parent.mkdir(parents=True, exist_ok=True)
        with LOG.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "cwd": data.get("cwd"),
                                 "treffer": treffer[:120]}, ensure_ascii=False) + "\n")
    except OSError:
        pass
    print(json.dumps({"decision": "block", "reason": (
        f"[ANKÜNDIGUNG-OHNE-TAT] Deine Antwort endet mit angekündigter Arbeit („{treffer[:80]}“), aber der Zug endet "
        "jetzt, und danach weckt dich nichts mehr. Starte die Arbeit in diesem Zug (Werkzeugaufruf; lange Jobs nur mit "
        "run_in_background oder Monitor, nie mit nohup/&, die melden kein Ende). Geht das nicht, schreib im letzten "
        "Absatz klar, dass es offen ist und worauf es wartet.")}, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa: BLE001 — Hook ist best-effort
        pass
    sys.exit(0)
