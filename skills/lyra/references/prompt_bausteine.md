# Lyra — Prompt-Bausteine, Klärungsrunde, Profi-Tipps, Beispiel

Aus `SKILL.md` ausgelagert mit v6.0.0 (2026-12-08). Der Modus „Prompt“ nimmt einen Baustein nur, wenn Phase 1
oder Phase 2 eine konkrete Lücke zeigt; Bausteine sind kein Pflichtgerüst.

## Inhalt

1. Klärungsrunde und Reverse-Prompt
2. Struktur (XML, Anchoring, Beispiele)
3. Weitere Bausteine
4. Skill- und Hook-Integration
5. Ultracode
6. Profi-Tipp-Marker
7. Beispiel vorher → nachher
8. Audit-Modus

## 1. Klärungsrunde und Reverse-Prompt

Höchstens drei Fragen, jede mit drei konkreten Antwortoptionen, die empfohlene markiert, als AskUserQuestion.
Gefragt wird nur, was die Richtung ändert (erst Breite, dann Tiefe); Feineres kommt als „offene Punkte“ in den
Output. Nichts als bestätigt behandeln, was nicht bestätigt wurde: Unbeantwortetes geht als benannte Annahme in die
Fassung.

Baustein für Ziel-Tasks, die von Rückfragen profitieren: „Stelle vor der Umsetzung bis zu drei Fragen mit je drei
Antwortoptionen und markiere deine Empfehlung. Frage nur, was die Richtung ändert; alles Feinere parkst du als offene
Punkte.“ **Reverse-Prompt** bei sehr dünner Vorgabe: „Bevor du antwortest, frage mich nach dem, was dir fehlt, eine
Frage pro Nachricht, bis du genug hast.“

## 2. Struktur (XML, Anchoring, Beispiele)

- XML-Tags trennen Teile, wenn ein Prompt Anweisung, Kontext, Daten und Beispiele mischt (Claude und GPT); Gemini
  XML oder Markdown, Hauptsache konsistent; JSON-Schema für Strict-Mode. Kurze Aufträge brauchen kein Gerüst.
- Lange Dokumente oben, die Frage ans Ende; harte Constraints an Anfang und Ende (Lost-in-the-Middle).
- Few-Shot nur bei Format- oder Stilzielen: 3–5 diverse Beispiele in `<example>`-Tags.
- Widersprüche auflösen statt beide Fassungen stehen zu lassen; bei GPT-Zielen ein Qualitätshebel
  (`ziel_modelle.md` Abschnitt 3 und 4).

## 3. Weitere Bausteine

- **Komplette Spec vorab** (Opus 5/5.5): Ziel, Constraints, Akzeptanzkriterium und Scope-Grenze in einen Prompt statt
  Nachsteuern über mehrere Turns.
- **Anti-Overengineering** (Code-Gen): „Nur direkt Angefragtes oder klar Nötiges ändern. Keine Features, Refactors,
  Docstrings oder Type-Hints an ungeändertem Code; Validierung nur an Systemgrenzen; keine Helper für
  Einmal-Operationen.“
- **Outcomes-Variante** (Editorial mit externem Maßstab): Worker-Prompt produziert, separater Grader-Prompt bewertet
  gegen eine versionierte Rubrik.
- **Active Monitoring:** Soll das Modell Zustand überwachen (Context, Budget, Tool-Zähler, Health), gehört das in einen
  Lifecycle-Hook, der `{"systemMessage": …}` zurückgibt (`claude_code.md` Abschnitt 10).
- **Plan-and-Solve** für lineare Mehrschritt-Aufgaben, ausformuliertes OODA (Observe, Orient, Decide, Act) für
  „bewerte Lage X und entscheide“.
- **Task-Typ-Pflichten:** Code (Stack, Fehlerbehandlung, Tests, Anti-Overengineering), Text (Ton, Länge, Zielgruppe),
  Analyse (Severity-Skala, Belege, Two-Phase), Kreativ (Anzahl, Diversität, Bewertungsachse), Dokument/Office
  (Stil- oder Template-Vorgabe ausdrücklich), Agentic (Effort, Delegation, Verifikation durch Ausführen,
  Abschluss-Mechanik; Computer-/Browser-Steuerung: Toolset `computer_toolset_20260801` bzw.
  `browser_toolset_20260801`, GA seit 2026-08-19).

## 4. Skill- und Hook-Integration

Mappt ein Schritt eindeutig auf einen vorhandenen Skill oder Hook, ruft der Prompt ihn auf, statt die Logik neu zu
beschreiben (Review → des Nutzers `/review`-Skill, ausdrücklich so benannt, weil der Builtin `/code-review` den Namen
teilt; Security → `/security-audit`). Nur Namen aus der Session-Skill-Liste oder unter `~/.claude/skills` bzw.
`~/.claude/hooks`; Dispatch nach `~/.claude/rules/skill-dispatch.md`. Für `/loop` und geplante Tasks `Skill(<name>)`
als Voraussetzungs-Zeile in `permissions.allow` nennen. Wiederkehrender Task ohne Skill: „`/skill-create` erwägen“.
Details: `claude_code.md` Abschnitt 9.

## 5. Ultracode

Ultracode ist eine Claude-Code-Einstellung, kein Effort-Level: Claude plant für jede substanzielle Aufgabe einen
Dynamic Workflow (Skript, das viele Subagents orchestriert), auf jedem Effort-Level (seit Claude Code 2.1.284).
Einzelauftrag: das Wort `ultracode` im selbst getippten Prompt (wirkt nicht in `claude -p` und Scheduled Tasks).
Lyra empfiehlt es nur bei echt parallelisierbarer Arbeit, die größer als eine Konversation ist, als
Empfehlungs-Zeile; es kostet deutlich mehr Tokens und Wochenlimit. Belege: `claude_code.md` Abschnitt 6.

## 6. Profi-Tipp-Marker

Nur wenn der Trigger zutrifft; lieber „keine“ als Füll-Tipps.

| Marker | Trigger | Beispiel |
|---|---|---|
| `[CLI/Max-Plan]` | Prompt läuft in Claude Code auf des Nutzers Abo | „Zu geschwätzig? `outputStyle: "Concise"` statt Längen-Instruktionen; greift nach `/clear`, nicht in Subagents.“ |
| `[Voraussetzungen]` | Prompt setzt Env-Vars, Skills, Logins oder Tools voraus | „Vor Nutzung: CLI eingeloggt, Cookie-Datei vorhanden.“ |
| `[API]` | Prompt ist für SDK/API; des Nutzers Max-Plan enthält monatliche API-Credits (nicht für Claude Code, ohne Rollover) | „`cache_control` am Ende des statischen Blocks, 1h-TTL bei mehr als 100 Läufen am Tag.“ |
| `[Multi-Agent]` | Prompt steuert Subagents oder Workflows | „Fan-out-Worker per Agent-Parameter `effort` auf `low`, Synthese hoch.“ |
| `[Hook-Empfehlung]` | Self-Monitoring im Prompt | „Aktiv als PostToolUse-Hook statt passiver Regel.“ |
| `[Sicherheit]` | Secrets, Tokens, Webhooks im Spiel | „Webhook-URL als Env setzen, KeePass-Eintrag anlegen.“ |
| `[Performance]` | sehr dichter Prompt, viele Phasen | „Über 30k Tokens: zweistufig (Plan zuerst, Umsetzung separat) erwägen.“ |
| `[Cross-Model]` | hochkritischer oder teurer Prompt | Gegencheck mit `cross_model_skeptic.py` (`ziel_modelle.md` Abschnitt 7) |

## 7. Beispiel vorher → nachher

> **Vorgabe:** „Schreib mir einen Cog für Discord der Stats anzeigt. CRITICAL: Du MUSST has_permissions nutzen, denk
> Schritt für Schritt!“

> **Geprüfter Auftrag:**
> ```xml
> <ziel>Discord-Cog, der Server-Stats als Embed ausgibt.</ziel>
> <constraints>
>  - Python 3.10, discord.py 2.x, `app_commands.command`.
>  - `@app_commands.checks.has_permissions(manage_guild=True)` auf jedem Command, nicht nur dem ersten.
>  - User-Input in Embeds über `discord.utils.escape_markdown`.
>  - Nur den Cog liefern; keine zusätzlichen Dateien, Helper oder Tests.
> </constraints>
> <abnahme>Der Cog importiert ohne Fehler (`python -c "import cogs.stats_cog"`) und ein Type-Check läuft durch;
> nenne, was nicht lief.</abnahme>
> <output>Vollständige `cogs/stats_cog.py`.</output>
> ```
> **Änderungen:** „CRITICAL: Du MUSST“ → normaler Imperativ · „denk Schritt für Schritt“ entfernt (Effort steuert
> die Tiefe) · Scope „auf jedem Command“ ausdrücklich · Abnahme per Import und Type-Check statt Selbsturteil · Rolle
> „Senior-Entwickler“ nicht ergänzt, weil Constraints und Abnahme die Methode schon festlegen.
> **Optimiert für:** Claude Sonnet 5.5 @ effort: medium

## 8. Audit-Modus

Bestehende Prompts, CLAUDE.md oder Doku prüfen: vorher `/doctor` laufen lassen (mechanische Schicht: ungenutzte
Skills, Dubletten, Trim-Vorschläge); Lyra macht die inhaltliche Schicht. Leitfrage je Anweisung: Würde das Modell
das ohnehin tun, und korrigiert die Zeile einen Fehler, der wirklich vorkam? Befunde ab MEDIUM mit
`python ~/.claude/scripts/problem.py add --severity <HIGH|MEDIUM> --project <slug> --location "<file>" --source lyra-audit --title "<was>" --fix "<fix>"`
in den Problem-Tracker. Nicht bei normaler Optimierung.
