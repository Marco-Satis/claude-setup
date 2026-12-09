# Meldungen an die Zentrale und aufs Handy (Global Rule)

> Seit 14.11.2026 (G252, der Nutzer-Entscheid Variante C): Claude-Meldungen gehen in den Eingang der Zentrale und per ntfy
> (`rc-mail.sh`) aufs Handy, nicht mehr nach Discord und nicht per Telegram. Die Discord-Bot-Kanäle der Discord_Bots-Dienste
> und die TikTok-Pipeline sind davon nicht betroffen. Format v2 seit 09.12.2026 (der Nutzer 10:31, alle fünf Fragen „Ja“,
> wz `setup/ntfy-meldungen-v2-bald-buendel-alle-min-session-b1d6`, Konzept `NTFY_KONZEPT_2026-12-09.md`). Betrieb der
> Zentrale (Eingang, ntfy-Server, Format, Stufen, Rückwege): `~/projects/Skills_&_Co/ZENTRALE_HANDBUCH.md`.

## Aufruf

```bash
RC_NOTIFY_KEY=gdrive_offsite ~/.claude/rc-notify.sh "Backup: Offsite-Sicherung scheitert seit 7 Tagen" \
  $'Was: Das Offsite-Backup scheitert seit dem 02.12., weil der Google-Drive-Login abgelaufen ist.\nFolge: Es gibt keine Kopie außerhalb von netcup.\nDu: Erneuere den Login am PC mit rclone config reconnect gdrive: (5 min).'
```

Hooks rufen `notify_fallback.send(titel, text, klasse="…")` auf (netcup direkt, PC per SSH nach netcup; dort den Schlüssel
als Textzeile `Schlüssel: …` mitgeben). Keine eigenen Webhooks, Bot-Token oder direkten ntfy- bzw. `rc-mail.sh`-Aufrufe in
neuen Skripten; die Formatierung macht nur die Zentrale (`zentrale_eingang.py`).

## Pflichtfelder

1. **Titel** `<Bereich>: <Kern>` (≤ 60 Zeichen, steht auf dem Sperrbildschirm), eingetragen in
   `~/.claude/scripts/meldungs_klassen.json`. Die Dringlichkeit zeigen Priorität und Symbol, nicht der Titel.
2. **`Was:`** 1–2 vollständige Sätze: was passiert ist und seit wann. **`Du:`** Handgriff mit Dauer, sonst „Nichts zu
   tun, nur zur Info.“ oder „Nichts zu tun, <wer> kümmert sich.“ Optional **`Folge:`** (ein Satz) und **`Link:`**.
   Fehlen die Felder, baut die Zentrale „Was“ aus den ersten ganzen Sätzen und setzt „Du: Details im Eingang“.
3. **Schlüssel** (`RC_NOTIFY_KEY`, z. B. `wg0`, `gdrive_offsite`) bei jedem Zustand: Er fasst Wiederholungen zusammen
   und lässt die Entwarnung die alte Meldung ersetzen. Vertrauliches: `RC_NOTIFY_VERTRAULICH=1`.

## Stufen

| Stufe | Klasse | Priorität | Wann | Nachts (23–7) |
|---|---|---|---|---|
| Notfall | ALARM mit `stufe: notfall` (Geld, Sicherheit, Login heute) | 5 | sofort | ja |
| Sofort | ALARM, UNKLASSIFIZIERT | 4 | sofort; gleicher Schlüssel höchstens 1× je 30 min | ja |
| Bald | ENTSCHEIDUNG | 3 | Bündel: erste Meldung sofort, danach höchstens 1 Push je 30 min; Session-Fragen erst nach 10 min ohne Antwort | nein, Digest |
| Leise | ENTSCHEIDUNG mit `stufe: leise` oder gleicher Schlüssel binnen 24 h | – | nur Morgen-Digest 07:45 und Abend 21:30 | – |
| Info | INFO, RAUSCHEN | – | nur Eingang, im Digest als Zahl | – |
| Entwarnung | INFO mit `stufe: entwarnung`, gleicher Schlüssel | 2 | ersetzt die Alarm-Meldung auf dem Handy | ja, still |

- **ALARM nur** für Ausfall ohne Selbstheilung, Geld, Sicherheit und Login ≤ 1 Tag. Selbst Geheiltes ist INFO,
  eine Entwarnung ist derselbe Schlüssel mit „wieder da/erledigt“, Tests tragen `Test: ` oder `TESTALARM` im Titel.
  Die Klasse im 3. Argument kann eine Meldung nur noch **senken**, nicht heben.
- **Kopfhörertest** (Titel `^Kopfhörertest`, Audio_Setup, der Nutzer 09.12.2026 10:50): immer sofort mit Priorität 4, tags wie
  nachts, ohne 30-min-Sperre, Klasse im 3. Argument wirkungslos, zählt nicht als Alarm im Digest.
- Wiederholt sich derselbe Schlüssel ohne Änderung, schreibt der Absender trotzdem; die Zentrale pusht höchstens 1× je
  24 h, der Rest steht im Digest. „erledigt“ in der Zentrale löscht eine gepushte Meldung vom Handy.
- Vertrauliches (Denylist-Projekte, `RC_NOTIFY_VERTRAULICH=1`, Inhaltswörter wie Bank, Konto, Arzt, Kunde) geht nur als
  Hinweis mit Stufe und Bereichswort aufs Handy; der Inhalt bleibt im Eingang, bis der Einmal-Link mit PIN beim Personal
  Agent steht (V3).
- **Wer einen neuen Titel einführt, trägt ihn in `meldungs_klassen.json` ein** (mit `kurz`, bei Bedarf `stufe`,
  `schluessel`, `bereich`), sonst kommt er als „neu“ sofort aufs Handy. Prüfen:
  `python3 ~/.claude/scripts/zentrale_eingang.py titel-pruefen`.
- Schwärzung (`secret_patterns.json`), Denylist-Projekte und Vorlagentext fürs öffentliche Topic setzen
  `rc-notify.sh`, `rc-mail.sh` und `zentrale_eingang.py` selbst durch.
- der Nutzer 02.12.2026 10:40 („auch Warnings … tagsüber durchkommen“) gilt weiter: Tagsüber kommt alles durch, nur
  zusammengefasst (Abstand 30 min statt 5 min seit 09.12.). Die Anwesenheitsregel vom 24.11. bleibt aufgehoben.

## Wenn die Session der Nutzer braucht

Der Stop-Hook `session_snapshot.py` liest nach jedem Zug den Status aus der letzten Antwort und meldet „braucht der Nutzer“
an die Zentrale. **Der letzte Absatz geht wörtlich aufs Handy** (höchstens 400 Zeichen): Die Bitte an der Nutzer steht deshalb
als letzter Absatz, in ganzen Sätzen, mit Handgriff und Dauer („Soll ich …? Antworte mit „ja“ (1 min).“). Antwortet
der Nutzer binnen 10 min, kommt kein Push. Gesammelte Punkte für später („liegt im der Nutzer-Block für Sonntag“) zählen nicht als
`braucht-marco`. Fragen und Freigaben selbst laufen per `SendMessage` an „Setup Server“
([session-disziplin](session-disziplin.md), Meldeweg zu der Nutzer).

## Eigene Meldewege anderer Projekte

Discord_Bots-Ablage, Trading (Kohorte D), UYM `feedback_pull.py`, PC-Wächter und der Personal Agent stellen ihre Texte
selbst auf Titel-Schema, Felder und Stufen um; der Personal Agent bleibt bei seinem eigenen Topic.
