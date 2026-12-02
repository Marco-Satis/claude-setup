# Meldungen an die Zentrale und aufs Handy (Global Rule)

> Seit 14.11.2026 (G252, der Nutzer-Entscheid Variante C): Claude-Meldungen gehen in den Eingang der Zentrale und per ntfy
> (`rc-mail.sh`) aufs Handy, nicht mehr nach Discord und nicht per Telegram. Die Discord-Bot-Kanäle der Discord_Bots-Dienste
> und die TikTok-Pipeline sind davon nicht betroffen. Betrieb der Zentrale (Eingang, ntfy-Server, Weckrufe,
> TikTok-Ereignisse, Rückwege): `~/projects/Skills_&_Co/ZENTRALE_HANDBUCH.md`.

## Aufruf

```bash
~/.claude/rc-notify.sh "<Titel>" "<Text>" [ALARM|ENTSCHEIDUNG|INFO|RAUSCHEN]
```

Hooks rufen `notify_fallback.send(titel, text, klasse="…")` auf (netcup direkt, PC per SSH nach netcup).
Keine eigenen Webhooks, Bot-Token oder direkten ntfy-Aufrufe in neuen Skripten.

## Klassen

| Klasse | Weg | Beispiele |
|---|---|---|
| ALARM | sofort aufs Handy (ntfy Prio 4), auch nachts, danach Eingang; mit eigenem ntfy-Server echter Titel + erste Textzeile | RC-Hosts down, Auth tot, Login ≤ 1 Tag, Speicher kritisch, mcp-memory hängt, Ausfälle (Heimnetz/FritzBox, Personal Agent, Chat-Connector, Codex-Daemon, Wochen-Update, Datenausfall) |
| UNKLASSIFIZIERT | wie ALARM, Titel „neu: …“ | Titel ohne Eintrag in `meldungs_klassen.json` |
| ENTSCHEIDUNG (Warnung) | Eingang + gebündelter Push nach höchstens 5 min, 7–23 Uhr auch während der Nutzer in der Zentrale schreibt; 23–7 Uhr keiner, nur Digest | Session wartet (Freigabe/Frage/Eingabe), Routine WARN/FAIL mit BRAUCHT, CVE, Reboot nötig |

der Nutzer 02.12.2026 10:40: „alle solche wichtigen, kritischen Meldungen, das müssen immer durchkommen … auch Warnings,
aber dann halt vielleicht nicht nachts, aber ansonsten auch tagsüber durchkommen“. Damit ist die Anwesenheitsregel vom
24.11. (Push erst nach 20 min Ruhe in der Zentrale) aufgehoben; Rückweg `ZENTRALE_ABWESEND_MIN=20`.
| INFO | nur Eingang, Zähler im Digest | Trading OK, Repo-Beobachtung, Speicher-Warnung |
| RAUSCHEN | nur Eingang | „Wochen-Update erledigt“ |

- Die Klasse kommt aus dem 3. Argument oder per Titel aus `~/.claude/scripts/meldungs_klassen.json`
  (erste passende Regex). **Wer einen neuen Titel einführt, trägt ihn dort ein** (mit `kurz`-Label), sonst kommt er
  als „neu“ sofort aufs Handy. Prüfen: `python3 ~/.claude/scripts/zentrale_eingang.py titel-pruefen`.
- Schwärzung (`secret_patterns.json`), Denylist-Projekte und Vorlagentext fürs öffentliche Topic setzen
  `rc-notify.sh`, `rc-mail.sh` und `zentrale_eingang.py` selbst durch.

## Wenn die Session der Nutzer braucht

Der Stop-Hook `session_snapshot.py` liest nach jedem Zug den Status aus der letzten Antwort und meldet „braucht der Nutzer“
an die Zentrale (gebündelter Push). Er trifft am sichersten, wenn die Bitte an der Nutzer als **letzter Absatz** steht und
direkt formuliert ist („Soll ich …?“, „Antworte mit …“, „„durch“ schreiben“). Gesammelte Punkte für später („liegt im
der Nutzer-Block für Sonntag“) zählen nicht als `braucht-marco`. Fragen und Freigaben selbst laufen per `SendMessage` an
„Setup Server“ ([session-disziplin](session-disziplin.md), Meldeweg zu der Nutzer).
