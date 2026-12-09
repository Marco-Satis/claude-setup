# Modell und Effort vorschlagen (Global Rule)

> der Nutzer 2026-12-05 09:17: Modell und Reasoning vorschlagen, um Token zu sparen.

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

## Routing für Subagents (der Nutzer 09.12.2026 23:40)

„… dass alles so niedrig wie möglich läuft, also quasi standardmäßig Sonnet, vor allem als Orchestrator … gerne Haiku
mitverwenden, wenn das dafür ausreichend ist.“ Die Hauptsession orchestriert auf Sonnet. Beim Start eines Subagents
(Agent-Tool oder Workflow) setzt die Session `model` und `effort` ausdrücklich auf die niedrigste Stufe, die reicht;
diese Regel ist der dafür nötige ausdrückliche Auftrag.

| Teilaufgabe | model | effort |
|---|---|---|
| Suchen, Dateien finden, Logs filtern, zählen, mechanisch ersetzen, git-Routine | haiku | weglassen |
| Standard: Code, Doku, Recherche, Bugfix mit bekannter Ursache | sonnet | low bis medium |
| Review, Diagnose mit mehreren Dateien | sonnet | medium |
| Unklare Ursache, Architektur, zweiter Fehlschlag auf Sonnet | opus | high |
| Sicherheitsprüfung (`security-reviewer`, `security-audit`) | opus | wie definiert |

Hochstufen statt vorsorglich hoch starten: Liefert die niedrige Stufe nichts Brauchbares, geht es eine Stufe höher.
Was in zwei, drei Werkzeugaufrufen geht, macht die Session selbst ohne Subagent. Eigene Agent-Definitionen tragen
Modell und Effort im Frontmatter; Standard der Session ist `effortLevel: medium`.

## Hinweise

- Ein Modellwechsel mitten in einer langen Session liest den ganzen Kontext neu ein. Deshalb am besten am Anfang
  eines Auftrags oder direkt nach einem Compact wechseln.
- Wochenlimit über 85 % ([LIMIT] im Kontext): eine Stufe sparsamer empfehlen.
- Routinen wählen ihr Modell selbst im Skript.
