# Alles Nützliche festhalten (Global Rule)

> der Nutzer 2026-11-16, 21:24 und 21:33: „Es geht mir nicht nur um Entscheidungen, sondern alles soll festgehalten werden:
> alles, was für dich nützlich ist, was für die Session nützlich ist, aber auch meine Entscheidungen … was Änderungen
> sind, was Neues gemacht wird oder Sonstiges.“ Befund 16.11.: Von 111 wz-Einträgen der letzten 7 Tage stammten 70 aus
> der Setup-Zentrale; die PC-Sessions hielten fast nichts selbst fest. Die automatischen Mitschriften (`session_logger`,
> 2.738 in einer Woche) enthalten nur Zähler und Schlagworte, keine Inhalte.

## Kernregel

Jede Session hält im selben Zug fest, was sie oder eine andere Session später brauchen könnte, nicht erst am Ende
der Arbeit und nicht nur auf Zuruf. Der Stop-Hook `hooks/wissen_schreibpflicht.py` erzwingt das: Nach einer Nachricht
des Nutzers mit Auftrag oder Festlegung, nach jeder Änderung (Edit/Write, git, Dienste, Aufgaben, Installationen,
Verschieben) und nach Zügen mit vielen Werkzeugaufrufen blockt er das Zugende einmal, wenn nichts geschrieben wurde.

## Was und wohin

Was alles zählt und wohin es geht, nennt der Hook beim Blocken (dazu der wz-Abschnitt der globalen `CLAUDE.md`).
mcp-Einträge müssen ohne den Chat verständlich sein; PROGRESS.md, HANDOVER oder JOURNAL ergänzen das nur.
Nicht festgehalten werden Secret-Werte, Inhalte fremder Mails oder Personendaten Dritter, reine Fragen ohne neues Wissen
und Zwischenstände, die im selben Zug überholt sind.

## Lesen gehört dazu

`hooks/memory_delta_watch.py` meldet jeder Session alle 2 min neue `setup-change`-Memories und neue Nexus-Einträge (wz) anderer
Sessions ([NEXUS-DELTA]); der PC bekommt die wz-Kopfdaten über `~/.claude/state/wz_delta.json`. Betrifft ein Eintrag
das eigene Thema, liest die Session ihn mit `wz get`, bevor sie weiterarbeitet. Vor jeder Antwort gilt außerdem
„Bestand zuerst“ ([reuse-leiter](reuse-leiter.md)).

Aus: `touch ~/.claude/flags/wissen_schreibpflicht.off` (nur der Hook; die Regel gilt weiter).
