# Modell und Effort vorschlagen (Global Rule)

> der Nutzer 2026-12-05 09:17: „bei größeren Aufträgen oder auch wirklich mittleren Aufträgen, dass du mir sagst, welches
> Modell und welches Reasoning ich nehmen sollte, um auch dementsprechend da ein bisschen Token zu sparen.“ Bisher
> arbeitet er fast immer mit Opus 5.5 auf Effort xhigh, auch bei kleinen Aufgaben.

## Kernregel

Bei jedem mittleren oder großen Auftrag nennt die Session **vor Arbeitsbeginn** in einer Zeile Modell und Effort:
`Empfehlung: <Modell> · <Effort> – <Grund in wenigen Wörtern>`. der Nutzer stellt selbst um (`/model`, `/effort` sind
UI-Kommandos). Passt die laufende Einstellung schon, genügt „Einstellung passt“. Bei kleinen Aufgaben schweigt die Regel.

| Auftrag | Empfehlung |
|---|---|
| Quittung, Status, Nachschlagen, kleine Text- oder Config-Änderung | Sonnet 5.5 · low bis medium |
| Mittlerer Auftrag: Skript, Bugfix mit bekannter Ursache, Doku, Plan nach Vorlage | Sonnet 5.5 · high oder Opus 5.5 · medium |
| Großer Auftrag: neues Programm, Architektur, Diagnose mit unklarer Ursache, Sicherheit | Opus 5.5 · high |
| Schwerste Fälle, lange autonome Läufe mit vielen Abhängigkeiten | Opus 5.5 · xhigh; max oder Fable nur auf des Nutzers Wunsch |

## Hinweise

- Ein Modellwechsel mitten in einer langen Session liest den ganzen Kontext neu ein. Deshalb am besten am Anfang
  eines Auftrags oder direkt nach einem Compact wechseln.
- Wochenlimit über 85 % ([LIMIT] im Kontext): eine Stufe sparsamer empfehlen.
- Routinen und Subagents wählen ihr Modell selbst in Skript oder Agent-Definition; die Regel gilt für des Nutzers Sessions.
