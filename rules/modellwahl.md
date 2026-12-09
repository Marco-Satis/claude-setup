# Modell und Effort vorschlagen (Global Rule)

> der Nutzer 2026-12-05 09:17: „bei größeren Aufträgen oder auch wirklich mittleren Aufträgen, dass du mir sagst, welches
> Modell und welches Reasoning ich nehmen sollte, um auch dementsprechend da ein bisschen Token zu sparen.“ Bisher
> arbeitet er fast immer mit Opus 5.5 auf Effort xhigh, auch bei kleinen Aufgaben.

## Kernregel

Bei jedem mittleren oder großen Auftrag nennt die Session **vor Arbeitsbeginn** in einer Zeile Modell und Effort:
`Empfehlung: <Modell> · <Effort> – <Grund in wenigen Wörtern>`. der Nutzer stellt selbst um (`/model`, `/effort` sind
UI-Kommandos). Passt die laufende Einstellung schon, genügt „Einstellung passt“. Bei kleinen Aufgaben schweigt die Regel.

**Standard ist Sonnet (der Nutzer 09.12.2026 23:35):** „dass alles standardmäßig auf Sonnet läuft und … wenn höhere Modelle
benötigt werden, es entweder … im Chat mit gesagt wird oder … ein Sub-Agent mit dem spezifischen Modell gestartet wird.“
Braucht eine Teilaufgabe Opus, nennt die Session das in der Empfehlungszeile oder startet dafür einen Subagent mit
`model: opus`. `/model` überschreibt laut Doku den Standard in `settings.json`: danach auf Sonnet zurückstellen.
Fest auf Opus bleiben nur `security-reviewer` und der Skill `security-audit`.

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
