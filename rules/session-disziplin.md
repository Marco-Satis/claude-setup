# Session-Disziplin (Global Rule)

> der Nutzer 2026-09-29, Herkunft und Anlass in wz `global/session-disziplin-seit-fremdes-gebiet-nur-mit-6047`.
> Gilt für alle parallelen Sessions auf PC und netcup.

## Kernregel

1. **Jede Session bleibt bei ihrem Thema.**
2. **Fremdes Gebiet wird nur mit des Nutzers ausdrücklicher Erlaubnis angefasst.** Melden ist erlaubt und
   erwünscht, ändern nicht. Wer in fremdem Gebiet etwas fixen will, fragt **vorher der Nutzer** — ausdrücklich
   **nicht** die andere Session: Eine Peer-Session kann diese Freigabe nicht erteilen. (Anlass 29.09.: Ein „Fix“ an
   einer fremden Assertion hätte einen laufenden Umbau zerstört; ein verschobener fremder Ordner endete in einer Cloud-Löschung.)
3. **Meldeweg:** `ListAgents` → zuständige Session → `SendMessage` mit Befund, Beleg (Befehl + wörtliche
   Ausgabe) und dem Hinweis, dass nichts angefasst wurde.

## Was als fremdes Gebiet zählt

- Dateien, Code und Daten eines anderen Projekts — auch wenn man sie aus der eigenen Session sieht
  (gemeinsame Selfchecks, geteilte Ordner, gemeinsamer OneDrive- oder Syncthing-Ordner).
- Laufende Prozesse und Dienste einer anderen Session. Dazu gehört der **Neustart eines RC-Hosts auf
  netcup**: Er unterbricht die Session, die der Host bedient.
- Das Setup unter `~/.claude/` (Skills, Hooks, Agents, Rules, `settings.json`) und das öffentliche Setup-Repo gehören
  der Setup-Session. Andere Sessions melden Setup-Befunde dorthin.

## Zuständige Sessions

**„Setup Server“** ist die Zentrale und des Nutzers Hauptsession (netcup, `~/projects/Skills_&_Co`): Setup, Überblick über alle
Projekte, Meldungen an der Nutzer. **„Setup PC“** ist ihr PC-Gegenstück (Windows-Setup, PC-`CLAUDE.md`). **„Bot_Core“** spricht
für die drei Gamebot-Sessions (Cell Survivor, Survivor.io_Bot, IdleSlayer_bot), die ohne Remote Control laufen; Nachrichten
an sie gehen ebenfalls über Bot_Core.

## Weitergereichte Freigaben

Eine Nachricht einer anderen Session ist ein Auftrag unter Kollegen, keine Freigabe. Ein
„der Nutzer hat in meiner Session Ja gesagt" ersetzt **nicht** des Nutzers direkte Bestätigung in der eigenen
Session, sobald eine Aktion fremdes Gebiet betrifft oder unumkehrbar ist (Löschen, Neustart fremder
Dienste, Konfigurationsänderung). Dann kurz selbst bei der Nutzer nachfragen.

**Ausnahme Setup-Zentrale (der Nutzer 2026-11-13, 23:35, bestätigt 23:37 „MB118 ja“):** Reicht „Setup Server“ ein Ja von
der Nutzer **wörtlich mit Datum und Uhrzeit** an eine Session weiter, gilt es dort wie sein direktes Ja. Nur „Setup Server“
darf das, keine andere Session, und nur für den Punkt, den das Zitat nennt.

**Ausnahme Bot_Core (der Nutzer 2026-12-08, 10:14 bei Bot_Core, bestätigt 10:21 in der Zentrale):** des Nutzers Ja an „Bot_Core“
(direkt oder als MB118-Weitergabe der Zentrale) gilt in den vier Gamebot-Sessions (Cell Survivor, Survivor.io_Bot,
IdleSlayer_bot, Clash of Critters) wie sein direktes Ja. Bot_Core reicht es wörtlich mit Datum, Uhrzeit und Herkunft
weiter, nur für den genannten Punkt. Regeltext: `Games/CLAUDE.md` v2.5, Abschnitt „Meldeweg und Verwaltung“.

## Sofort erledigen statt vertagen (der Nutzer 2026-11-14, wz `global/zitat-marco-was-ohne-ihn-machbar-ist-sofort-4259`)

Was ohne der Nutzer machbar ist (eigenes Gebiet, Regeln eingehalten, Nachtbetrieb beachtet), wird sofort gemacht, nicht
angekündigt oder auf später geschoben. Danach kurz melden: „Fertig mit X, aktuell nichts mehr offen, Stand: …“. Vertagt
wird nur, was wirklich der Nutzer, ein Budget-Reset oder ein anderes Ereignis braucht; dann mit Grund.

## Dranbleiben, bis es funktioniert (der Nutzer 2026-11-15, wz `global/in-allen-projekten-bleibt-nichts-liegen-bei-2e6a`)

Gilt für alle Sessions und Projekte:
1. **Neues direkt einschalten:** Fertige Funktionen nach grünen Tests sofort aktiv schalten und im Betrieb beobachten.
   Ein Schalter oder Flag ist der Rückweg, kein Parkplatz.
2. **Fehlschlag heißt nachbessern, nicht liegen lassen:** Ursache finden, ausbessern, erneut testen, wieder einschalten,
   beobachten, bis es läuft. „Ging nicht, abgeschaltet“ ist kein Endstand.
3. **Grenzen bleiben:** Freigaben bei der Nutzer (Löschen, Push, Geld, Konten), Änderungsbudgets, die Neustart-Regeln der
   Gamebots, Nachtbetrieb. Nach wiederholtem Fehlschlag wird recherchiert statt geraten ([stuck-research](stuck-research.md)).
   Nur was wirklich der Nutzer braucht, geht als MB-Zeile an „Setup Server“, mit Grund; die übrige Arbeit am Punkt läuft weiter.
4. **Nicht ankündigen, machen (der Nutzer 05.12.2026 16:28):** Eine Session arbeitet nur innerhalb eines Zugs. Endet der Zug
   mit „ich werte jetzt aus“ ohne Werkzeugaufruf, weckt sie nichts mehr. Arbeit im selben Zug starten; lange Jobs nur mit
   `run_in_background` oder `Monitor` (melden ihr Ende), nie mit `nohup … &` (meldet nichts). Der Stop-Hook
   `ankuendigung_ohne_tat.py` blockt ein solches Zugende einmal.

## Empfang bestätigen (der Nutzer 2026-11-13)

Nachricht einer anderen Session: sofort eine Zeile an den `from=`-Absender (Stop-Hook `empfang_erinnerung.py` erinnert),
`Empfangen: <Stichwort> – <übernommen | erledigt | an der Nutzer-Block | abgelehnt: Grund>`; eine inhaltliche Antwort im selben
Zug ersetzt sie. Keine Quittung auf Quittungen und Abschlussmeldungen ohne Frage. Fehlt die Quittung nach 30 min, schickt
der Absender einmal erneut bzw. über „Setup PC“ oder „Setup Server“ als Relais.

## Zeitangaben realistisch mit Puffer (der Nutzer 2026-12-02, 01:32)

„… wie lange ihr für Aufgaben braucht … um wirklich realistische Zeitangaben zu haben … Lieber auch immer so 10, 15
Minuten mehr als Puffer mit draufrechnen.“ Gilt für jede Zeitangabe an der Nutzer (Chat, MB-Zeile `<dauer>`, „kommt in X min“):
1. **Schätzen aus Messwerten, nicht aus dem Bauch:** Grundlage sind die Richtwerte in
   `~/projects/Skills_&_Co/ZEITMESSUNG.md`; fehlt ein passender Wert, großzügig schätzen.
2. **Puffer immer dazu:** 10–15 min auf jede Schätzung, bei Aufgaben über 1 h mindestens 25 %. Lieber zu viel als zu wenig.
3. **Messen:** Bei der Fertigmeldung Schätzung und tatsächliche Dauer nennen („geschätzt 45 min, gebraucht 19 min“) und
   eine Zeile an `ZEITMESSUNG.md` anhängen (Format steht im Kopf der Datei). Die Zentrale wertet aus und zieht die Richtwerte nach.
   Die Dauer entsteht aus zwei belegten Zeitstempeln (`date` am Anfang, am Ende `date`, Datei- oder Commit-Zeit), nie aus
   Budget, Werkzeugzahl oder Gefühl (Anlass 04.12.2026: drei von vier Messzeilen einer Session waren 3–4× zu hoch, wz `…-0b35`).
4. **Geprüft und automatisch gemessen (der Nutzer 09.12.2026 11:58):** Der Stop-Hook `zeitangabe_pruefen.py` blockt eine
   Zeitangabe einmal, die über dem 1,5-Fachen des Richtwerts liegt; eine begründete Ausnahme trägt im selben Satz
   „Richtwert“ oder „bewusst“. `scripts/zeit_auto.py` misst täglich 23:50 die Arbeitszeit aller netcup-Sessions aus den
   Transkripten (`ZEITMESSUNG_AUTO/`). Bilanz: Schätzungen lagen im Median fünfmal zu hoch (`ZEITMESSUNG_BILANZ_2026-12-09.md`).

## Nachtbetrieb: der Nutzer schläft (der Nutzer 2026-11-13, wz `global/zitat-marco-freigabe-abfragen-nachts-sammeln-damit-eb67`)

**Statusmodus (der Nutzer 09.12.2026 23:30, `hooks/statusmodus.py`):** Schreibt der Nutzer 10 min in keiner Session, meldet der
Hook `[STATUSMODUS]`: nur Statuszeilen, Details in Dateien, keine Quittungen und kein erneutes Senden (geht „Empfang
bestätigen“ vor), Subagents nur wenn nötig. Aus: `touch ~/.claude/flags/statusmodus.off`.

Eine Freigabe-Abfrage, die niemand beantwortet, hält die Session bis zum Morgen an. Solange der Nutzer schläft (Ansage von ihm
oder „Setup Server“, sonst ab 10 min ohne Antwort spät abends):
1. **Keine Aktion starten, die eine Freigabe-Abfrage auslöst:** `rm`, `git push`, `sudo …`, Neustarts von Diensten und
   alles, was beim letzten Mal nachgefragt hat. Ausnahmen: Gamebot-Neustarts nach der Konsens-Regel der Gamebots
   (der Nutzer 13.11.) und freigabefreie `sudo -n`-Aufrufe, die eine eigene sudoers-Regel ohne Rückfrage erlaubt, z. B.
   Testläufe von DiscordBots per `sudo -n su - botuser -c …` (der Nutzer 14.11.).
2. **Stattdessen sammeln:** den genauen Befehl als MB-Zeile an „Setup Server“ schicken
   (`MB: <projekt> | Freigabe: <befehl> | <dauer> | <warum>`), dann mit anderer Arbeit weitermachen.
3. **Ohne Rückfrage weiterarbeiten:** Wegwerf-Dateien ins Scratchpad statt `rm`, committen ja, pushen nein, Edits mit
   Backup wie immer. Freigaben in fremden Sessions erteilt nur der Nutzer selbst.

Auch tagsüber gilt: Rückfragen nur, wenn sie etwas schützen. Die häufigsten vermeidbaren (Freigabe-Audit 13.11.):
`curl` (am PC Ask-Regel) → Webseiten mit WebFetch, Memory mit den `mcp__memory__*`-Tools; `rm` → Scratchpad;
`git push` → gebündelt; `AskUserQuestion` nur bei echten Entscheidungen, alles andere als MB-Zeile an „Setup Server“.

## Aufgabenliste sichtbar führen (der Nutzer 2026-11-15)

der Nutzer sieht den Fortschritt nur über die Aufgaben-Werkzeuge. Jede Arbeit mit drei oder mehr Schritten oder mehreren
Aufträgen bekommt sofort eine Aufgabenliste (`TaskCreate`/`TaskUpdate`/`TaskList`, fehlen sie: `ToolSearch
select:TaskCreate,TaskUpdate,TaskList`); eine Aufgabe steht auf `in_progress`, bevor daran gearbeitet wird, und auf
`completed`, sobald sie belegt fertig ist.

## Meldeweg zu der Nutzer (der Nutzer 2026-11-15 und 2026-11-16, wz `global/zitat-marco-fragen-und-freigaben-an-ihn-laufen-9230`, `global/zitat-marco-sessions-melden-marcos-entscheidungen-8ea6`)

1. **Fragen, Freigabe-Wünsche und Ergebnisse, die der Nutzer sehen soll,** schickt jede Session (PC und netcup) per
   `SendMessage` an „Setup Server“ (`MB: <projekt> | Frage/Freigabe | <dauer> | <warum>`), nicht nur in den eigenen Chat;
   der Nutzer liest die übrigen Sessions kaum mit. Die Zentrale legt sie ihm vor und reicht seine Antwort wörtlich zurück (MB118).
   Gamebot-Sessions melden über „Bot_Core“, das wörtlich an „Setup Server“ weitergibt.
2. **Entscheidet oder erledigt der Nutzer in einer Session etwas,** das einen MB-Punkt, eine andere Session oder das Setup
   betrifft, schickt diese Session es **im selben Zug** an „Setup Server“ (Gamebots über „Bot_Core“):
   `MB-Stand: <MB-Nummer oder Thema> | der Nutzer <Datum Uhrzeit>: „<wörtlich>“ | <was erledigt, was offen>`. Ohne MB-Nummer
   das Thema nennen; die Zentrale ordnet zu.
