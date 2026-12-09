# Herkunft und Anlass der globalen Regeln

Wörtlich aus `~/.claude/rules/*.md` verschoben am 09.12.2026 (Kürzen von der Nutzer freigegeben). Nur Nachschlagewerk:
Maßgeblich sind allein die Regeldateien; Aussagen hier können überholt sein.

## session-disziplin.md

> Zu „Kernregel“ Punkt 2: (Anlass 29.09.: Ein „Fix“ an
> einer fremden Assertion hätte einen laufenden Umbau zerstört; ein verschobener fremder Ordner endete in einer Cloud-Löschung.)

> Zu „Zeitangaben“ Punkt 3: (Anlass 04.12.2026: drei von vier Messzeilen einer Session waren 3–4× zu hoch, wz `…-0b35`).

## zentrale-meldungen.md

> Kopfblock, Herkunftsangaben: Seit 14.11.2026 (G252, der Nutzer-Entscheid Variante C). Format v2 seit 09.12.2026 (der Nutzer 10:31, alle fünf Fragen „Ja“,
> wz `setup/ntfy-meldungen-v2-bald-buendel-alle-min-session-b1d6`, Konzept `NTFY_KONZEPT_2026-12-09.md`).

## backup-aufbewahrung.md

> der Nutzer 2026-11-13 (CellSurvivor-Session, an die Setup-Zentrale weitergegeben): „Solche Sachen müssen
> standardmäßig immer mitgemacht werden, dass alte Dateien von Haus aus regelmäßig aufgeräumt werden bei all
> meinen Projekten." Anlass: 309 alte `.bak` in CellSurvivor, 847 auf netcup. „Backup vor Edit" hatte keine
> Aufbewahrungsregel.

> Zu „Sessions machen es selbst mit“ Punkt 3: Anlass CoD 13.11.:
> „0 Dubletten“ gemeldet, 87 Einträge verloren.

## native-skills-erkennung.md

> Anlass 2026-08-14: Eine Session stritt `/goal` ab, weil sie nur Skill-Ordner, `~/.claude/commands/` und CLI-Flags
> geprüft hatte; native UI-Kommandos sind von dort aus unsichtbar. der Nutzer nutzt `/goal` regelmäßig.

## routine-reports.md

> der Nutzer-Entscheid 2026-08-14: der Nutzer sieht die Server-Routinen nicht. Sie laufen per cron/systemd auf netcup, ihre Logs
> liest niemand, und was sie brauchen (fehlender Login, leeres Secret, Rate-Limit) blieb unsichtbar, bis etwas kaputtging.

> Zu „`BRAUCHT:`-Zeilen“ (seit 2026-11-12): Anlass: Der
> Lyra-Wochenlauf meldete zweimal „Patch liegt bereit, nicht angewendet“ nur im Text, der Report sagte
> „braucht nichts“, und Lyra blieb zwei Wochen auf altem Stand.

## stuck-research.md

> der Nutzer-Entscheid 2026-07-23. Auslöser war der RC-Ausfall desselben Tages: statt die
> Fehlermeldung nachzuschlagen wurde eine plausible, aber **falsche** Ursachen-These
> (OAuth-Refresh-Race) gebaut und schon halb implementiert. Die richtige Ursache stand
> in einer Memory und im Journal. Kosten: eine Fehl-Diagnose plus Arbeit am falschen Fix.
> Zu „Was VOR der Websuche kommt“: im RC-Fall stand die Antwort dort (in `memory_search`).

## secret-handling.md

> Token im Chat gepostet (Lesson 2026-05-16): der Nutzer postete versehentlich seinen Anthropic-API-Key im Claude-Chat; der Key lag danach in mindestens 4 Persistenz-Schichten
> (Transcript-JSONL, PreCompact-Backup, Anthropic-Server-Logs, ggf. Hook-Logs). Lehre: aktive Durchsetzung statt Doku-Hoffnung.

## reuse-leiter.md

> der Nutzer-Entscheid 2026-09-30, TikTok-Auswertung A1 #6 (Idee „vier Pflichtfragen" bzw. Ponytail,
> bewusst als Rule statt als Tool übernommen). Lücke: `/gate` und `/review` greifen erst im
> Review, nicht beim Schreiben.

> Zu „Bestand zuerst“ (2026-11-16): Anlass: Auf „Memories werden nicht aktiv
> geschrieben“ baute die Zentrale einen neuen Stop-Hook, bevor sie die vier vorhandenen Memory-Hooks und die live
> geschaltete Merkliste (Phase M) gesichtet hatte; der Nutzer musste nachfragen.

## modellwahl.md

> der Nutzer 2026-12-05 09:17: „bei größeren Aufträgen oder auch wirklich mittleren Aufträgen, dass du mir sagst, welches
> Modell und welches Reasoning ich nehmen sollte, um auch dementsprechend da ein bisschen Token zu sparen.“ Bisher
> arbeitet er fast immer mit Opus 5.5 auf Effort xhigh, auch bei kleinen Aufgaben.

## festhalten.md

> Befund 16.11.: Von 111 wz-Einträgen der letzten 7 Tage stammten 70 aus
> der Setup-Zentrale; die PC-Sessions hielten fast nichts selbst fest. Die automatischen Mitschriften (`session_logger`,
> 2.738 in einer Woche) enthalten nur Zähler und Schlagworte, keine Inhalte.

## docx-visual-check.md

> Erarbeitet 2026-08-25 (NTE-Session, auf netcup verifiziert): Der erste gerenderte Blick zeigte drei Layoutfehler, die
> jede XML-Prüfung passiert hätten (umbrechende Tabellenköpfe „Slot/s“ und „Ran/g“, Fußzeile mit gemischten Schriftgrößen).

## memory-ownership.md

> der Nutzer-Entscheid 2026-09-29. Ein Store (mcp-memory-service), logisch getrennt per Tags —
> bewusst keine drei Datenbanken (je Instanz ~2 GB RAM, Suche/Backup/Konsolidierung dreifach).

## setup-konsistenz.md

> Anlass (2026-11-11): Nach der Umstellung auf ein Gedächtnis (27.10.) verwiesen Projekt-CLAUDE.md weiter auf
> Datei-Memories und auf mcp als „semantische Memory mit allen Sessions“.

## gamebot-reuse-first.md

> Umzug abgeschlossen 08.12.2026 (der Nutzer-Beschluss 01.12., Regel-Audit; Beleg Bot_Core 10:11 mit Zeilen 100–148 aus
> `C:\Users\<user>\Games\CLAUDE.md` v2.4).
