# Festgefahren → Pflicht-Websuche (Global Rule)

> der Nutzer-Entscheid 2026-07-23. Auslöser war der RC-Ausfall desselben Tages: statt die
> Fehlermeldung nachzuschlagen wurde eine plausible, aber **falsche** Ursachen-These
> (OAuth-Refresh-Race) gebaut und schon halb implementiert. Die richtige Ursache stand
> in einer Memory und im Journal. Kosten: eine Fehl-Diagnose plus Arbeit am falschen Fix.

## Kernregel

Wenn ein Problem **nicht gelöst werden kann**, wird recherchiert — nicht geraten.
Nicht erst wenn wir uns im Kreis drehen, sondern **sobald klar ist, dass Wissen fehlt.**

Kanonischer Rechercheur: **`web-researcher`-Agent** via Agent-Tool
(`subagent_type: "web-researcher"`). Delegiert, eigener Kontext, mehrere parallele
Suchen, Report als Datei. Kostet keinen Hauptkontext.

## Pflicht-Auslöser (jeder einzelne genügt)

1. Hook `stuck_detector.py` meldet `[FESTGEFAHREN]` (3× dieselbe Fehlersignatur oder 6 verschiedene in 30 min).
2. Ich bin drauf und dran zu schreiben: „vermutlich", „wahrscheinlich liegt es an",
   „könnte daran liegen" — als **Grundlage für eine Änderung**. Vermutung als Fix-Basis
   ist der verbotene Zustand.
3. Ich will einen **Workaround** vorschlagen, statt die Ursache zu verstehen.
4. Ich will melden, dass etwas **nicht geht / nicht lösbar / unklar** ist.
5. Zweite Hypothese, nachdem die erste widerlegt wurde — spätestens dann fehlt Wissen.
6. Es geht um eine **fremde Fehlermeldung** (Tool, Library, API, systemd, Discord, …),
   deren genaue Semantik ich nicht sicher belegen kann.

## Was VOR der Websuche kommt

Erst `memory_search` (Recall-First, im RC-Fall stand die Antwort dort), dann Primärquellen lokal (Logs, `journalctl`,
Config, Code; Always-Read-Never-Guess in der globalen `CLAUDE.md`), bei Library-Fragen context7, dann `web-researcher`.

## Was in den Recherche-Prompt gehört

- Die **wörtliche** Fehlermeldung (nicht paraphrasiert)
- Tool + Version, OS, relevante Config
- Was schon probiert wurde **und warum es scheiterte**
- Die konkrete offene Frage, nicht das Thema allgemein
- Datei-Inhalte nur via Read-Tool lesen (siehe [Subagent-Datei-Reads](subagent-file-reads.md))

## Nach dem Report

Das Ergebnis **explizit gegen die eigene bisherige These prüfen** und einen Widerspruch
benennen, statt ihn zu glätten. Erkenntnis, die eine Fehl-Diagnose korrigiert, gehört
als mcp-Memory gespeichert (bei Setup-Themen mit Tag `setup-change`).
