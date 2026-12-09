#!/usr/bin/env python3
"""zeitangabe_pruefen.py — Stop-Hook (der Nutzer 09.12.2026 11:58, Hebel B aus ZEITMESSUNG_BILANZ_2026-12-09.md).

Befund: Die Sessions schätzen im Median fünfmal zu lang (Faktor 0,20, n = 70 belegte Zeilen); nach der Umstellung der
Richtwerte am 08.12. immer noch dreifach (0,30). Die Richtwert-Tabelle steht im Kopf von
~/projects/Skills_&_Co/ZEITMESSUNG.md, wird aber beim Schätzen nicht benutzt.

Der Hook liest die letzte Antwort, findet vorausschauende Zeitangaben („dauert ca. 45 min“, „Bauzeit etwa 2 h“,
„kommt in 30 min“), ordnet sie über Stichwörter im selben Satz einer Aufgabenart zu und vergleicht mit der Angabe-Spalte
der Richtwerte. Liegt die Angabe über dem 1,5-fachen davon, blockt er das Zugende EINMAL mit dem passenden Richtwert.
Kein Block, wenn der Satz „Richtwert“ oder „bewusst“ enthält (begründete Ausnahme) oder die Arbeit mengengebunden ist.
Jede gefundene Angabe (auch ohne Block) landet in ~/.claude/logs/zeitangaben.jsonl; zeit_auto.py paart sie mit der
gemessenen Zugdauer. Aus: touch ~/.claude/flags/zeitangabe_pruefen.off
"""
import json
import re
import sys
import time
from pathlib import Path

H = Path.home()
FLAG_OFF = H / ".claude/flags/zeitangabe_pruefen.off"
LOG = H / ".claude/logs/zeitangaben.jsonl"
FAKTOR = 1.5          # Toleranz über der Angabe-Spalte, bevor geblockt wird
STANDARD = 45         # Angabe, wenn keine Art erkennbar ist (größte übliche Angabe der Tabelle)

# Art, Stichwörter (erster Treffer gewinnt), typisch, Angabe an der Nutzer. Stand: ZEITMESSUNG.md, Auswertung 08.12.2026.
ARTEN = [
    ("server-block", r"server-block|upgrade|restore|neuinstallation", 75, 100),
    ("seite-neu", r"design-tor|neue seite|seite neu|landingpage|dashboard neu", 60, 90),
    ("zeichnungssatz", r"zeichnungssatz|zeichnungen neu|umrechnen", 18, 30),
    ("seite-iteration", r"seite|artifact|iteration|fassung|nachbesser", 5, 15),
    ("fix-deploy", r"deploy|suite|neustart|release", 25, 40),
    ("push", r"\bpush|scans?\b", 3, 10),
    ("doku", r"doku|claude\.md|progress|readme|handover|journal", 5, 15),
    ("bericht", r"bericht|analyse|auswert|recherch|prüf|pruef|untersuch|diagnose|bilanz", 7, 20),
    ("feature", r"feature|skript|script|hook|routine|baue|bauen|bauzeit|umbau|werkzeug", 30, 45),
    ("fix", r"\bfix|bug|fehler|korrektur", 10, 20),
    ("sudo-block", r"sudo", 15, 30),
]
MENGE = re.compile(r"[×x]\s*\d|\bje\s+\w+\s+\d|pro (stück|datei|bild|waffe|eintrag)|upload|hochladen|messlauf|"
                   r"durchlauf|batch|stapel|\bbilder\b|fotos", re.I)
AUSNAHME = re.compile(r"richtwert|bewusst", re.I)
FUER_MARCO = re.compile(r"\b(du|dich|dir|dein\w*|deine\w*)\b|handgriff", re.I)   # des Nutzers eigene Schritte zählen nicht
VERGANGEN = re.compile(r"geschätzt(?!:)|geschaetzt(?!:)|gebraucht|brauchte|dauerte|gedauert|tatsächlich|tatsaechlich|hat \d+|seit \d|vor \d|"
                       r"\bwar(en)?\b|lag(en)?\b", re.I)
# Vorausschauendes Signal, dann optional ca./etwa, dann Zahl(en) und Einheit.
ANGABE = re.compile(
    r"(?P<sig>dauert|dauern|dauer:|brauche ich|braucht(?! \w+ \d+ min gebraucht)|benötigt|benoetigt|"
    r"bauzeit|aufwand|fertig in|kommt in|bin in|schätzung:?|schaetzung:?|geschätzt:|rechne mit|plane)"
    r"[^.\n\d]{0,30}?(?:ca\.|etwa|rund|gut|knapp|höchstens|bis zu|unter)?\s*"
    r"(?P<a>\d+(?:[,.]\d+)?)\s*(?:(?:–|-|bis)\s*(?P<b>\d+(?:[,.]\d+)?))?\s*(?P<e>minuten|min\b|stunden|std\b|h\b)",
    re.I)


def _zahl(s: str) -> float:
    return float(s.replace(",", "."))


def angaben(text: str) -> list[dict]:
    """Alle vorausschauenden Zeitangaben im Text, mit Art, Minuten und Richtwert."""
    out = []
    text = re.sub(r"\b(ca|inkl|bzw|evtl|ggf|vsl|zzgl|max)\.", r"\1", text or "", flags=re.I)  # Abkürzungen trennen keinen Satz
    for satz in re.split(r"(?<=[.!?])\s+|\n", text):
        if VERGANGEN.search(satz) or FUER_MARCO.search(satz):
            continue
        for m in ANGABE.finditer(satz):
            wert = _zahl(m.group("b") or m.group("a"))   # Spanne: Obergrenze zählt
            minuten = wert * 60 if m.group("e").lower() in ("h", "std", "stunden") else wert
            if minuten < 1 or minuten > 24 * 60:
                continue
            art, typ, angabe = "unbekannt", None, STANDARD
            for name, rx, t, a in ARTEN:
                if re.search(rx, satz, re.I):
                    art, typ, angabe = name, t, a
                    break
            out.append({"minuten": round(minuten), "art": art, "typisch": typ, "angabe_richtwert": angabe,
                        "menge": bool(MENGE.search(satz)), "ausnahme": bool(AUSNAHME.search(satz)),
                        "satz": satz.strip()[:200]})
    return out


def zu_hoch(a: dict) -> bool:
    return not a["menge"] and not a["ausnahme"] and a["minuten"] > a["angabe_richtwert"] * FAKTOR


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
            return ""
        if e.get("type") == "assistant":
            txt = _text((e.get("message") or {}).get("content"))
            if txt.strip():
                return txt
    return ""


def main() -> None:
    try:
        data = json.load(sys.stdin)
    except Exception:  # noqa: BLE001
        return
    if not isinstance(data, dict) or FLAG_OFF.exists():
        return
    gefunden = angaben(letzte_antwort(data))
    if not gefunden:
        return
    blocken = None if data.get("stop_hook_active") else next((a for a in gefunden if zu_hoch(a)), None)
    try:
        LOG.parent.mkdir(parents=True, exist_ok=True)
        with LOG.open("a", encoding="utf-8") as fh:
            for a in gefunden:
                fh.write(json.dumps({"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "session_id": data.get("session_id"),
                                     "cwd": data.get("cwd"), **a, "zu_hoch": zu_hoch(a),
                                     "geblockt": a is blocken}, ensure_ascii=False) + "\n")
    except OSError:
        pass
    if not blocken:
        return
    b = blocken
    richt = (f"typisch {b['typisch']} min, Angabe an der Nutzer {b['angabe_richtwert']} min" if b["typisch"]
             else f"ohne erkennbare Art höchstens {b['angabe_richtwert']} min")
    print(json.dumps({"decision": "block", "reason": (
        f"[ZEITANGABE] Deine Antwort nennt {b['minuten']} min („{b['satz'][:90]}“). Für die Art „{b['art']}“ sagt die "
        f"gemessene Richtwert-Tabelle {richt} (Kopf von ~/projects/Skills_&_Co/ZEITMESSUNG.md). Bilanz 09.12.: Sessions "
        "schätzen im Median fünfmal zu lang. Korrigiere die Angabe auf den Richtwert. Ist sie wirklich größer "
        "(mengengebunden, mehrere Aufgaben, Design-Tor V), nenn im selben Satz den Grund mit dem Wort „Richtwert“ oder "
        "„bewusst“.")}, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa: BLE001 — Hook ist best-effort
        pass
    sys.exit(0)
