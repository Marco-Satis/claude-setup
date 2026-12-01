# Server-Routinen: Report-Pflicht (Global Rule)

> der Nutzer-Entscheid 2026-08-14: der Nutzer sieht die Server-Routinen nicht. Sie laufen per cron/systemd auf netcup, ihre Logs
> liest niemand, und was sie brauchen (fehlender Login, leeres Secret, Rate-Limit) blieb unsichtbar, bis etwas kaputtging.
> Betrieb (Evidenz-Modell, Wrapper der Bestandsroutinen, Checkliste für `routine_audit.py`):
> `~/projects/Skills_&_Co/ZENTRALE_HANDBUCH.md`.

## Pflicht 1 — jede Routine schreibt am Ende eine MD

Gilt für **jede** Routine auf dem Server (netcup), bestehende wie künftige. Ziel:
`~/projects/Skills_&_Co/ROUTINE_REPORTS/<name>_<YYYY-MM-DD>.md` (synct zum PC).

> PC-Aufgaben: Stand und Ausweitung (Setup PC) in wz `setup/pc-aufgaben-ohne-routine-audit-eintrag-laut-pc-f1b3`.

Nicht selbst formatieren — Helper nutzen (oder die Routine über `routine_wrap.sh` starten):

```bash
{
  echo "## Was lief"
  echo "- ..."
  echo
  echo "## BRAUCHT"
  echo "- fehlender gh-Login -> Feeds unauthentifiziert"   # oder weglassen
} | ~/.claude/scripts/routine_md.sh <name> OK|WARN|FAIL
```

Der Helper setzt Kopfzeile (Status, Host, Plan) und ergänzt `## BRAUCHT` automatisch mit
„nichts", falls der Abschnitt fehlt — **„braucht nichts" ist damit eine explizite Aussage,
keine Lücke.** `ROUTINE_PLAN` als env setzen, wenn der Plan im Report stehen soll.

Der Helper ist best-effort: schlägt das Schreiben fehl, exitet er 0. Eine Routine darf
**nie** am Reporting scheitern.

## Bedarf ausdrücklich melden: Zeilen `BRAUCHT: …` (seit 2026-11-12)

Eine Routine, die über `routine_wrap.sh` läuft, meldet alles, was der Nutzer oder die Zentrale
tun oder entscheiden muss, als **eigene Ausgabezeile, die mit `BRAUCHT: ` beginnt**. Der Wrapper
übernimmt diese Zeilen wörtlich in den BRAUCHT-Block, stuft den Lauf mindestens auf WARN, und der
Session-Start-Digest legt sie vor. Hinweise im Fließtext erkennt er nicht — Anlass: Der
Lyra-Wochenlauf meldete zweimal „Patch liegt bereit, nicht angewendet“ nur im Text, der Report sagte
„braucht nichts“, und Lyra blieb zwei Wochen auf altem Stand. Routinen mit `claude -p` schreiben
die Pflicht zur `BRAUCHT:`-Zeile in ihren Auftragstext.

## Neue Routine

Wer eine Routine anlegt, meldet sie an „Setup Server“ zum Eintrag in `routine_audit.py` (Checkliste im Handbuch).
Immer: Report wie oben, `claude -p` nur mit `--no-session-persistence`, `flock` bei allem, was Geld oder Tokens kostet
(siehe `hintergrundjobs-doppelstart`).
