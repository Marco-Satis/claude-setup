# Lyra — Andere Ziel-Modelle und Multi-Model-Routing

Nachschlagewerk für `--target codex|gpt|gemini|deepseek|nano` und für die Routing-Zeile im Output.

## Inhalt

1. Abrechnung und Pflicht-Gate
2. Routing-Tabelle (vollständig)
3. `--target codex`
4. `--target gpt`
5. `--target gemini`, `deepseek`, `nano`
6. Consult-Express-Mode
7. Cross-Model-Self-Review

## 1. Abrechnung und Pflicht-Gate

Seit dem Multi-AI-Ausbau laufen Prompts nicht mehr nur auf Claude. der Nutzer hat **Codex** (OpenAI-CLI über des Nutzers ChatGPT-Abo, seit 2026-12-04 **Go** statt Plus, ohne Modell-Pin, Code-Spezialist, Agent `codex-bridge`), die **ChatGPT-App** selbst (dasselbe Abo, allgemeine Nutzung — `--target gpt`, seit v4.20 eigenes Ziel statt Codex-Fußnote), **Gemini** (Offload/Second-Opinion über die bezahlte Gemini-API, `gemini_call.py`), **DeepSeek** (V4) und **Nano Banana** (Bild) live. **Abrechnung nicht verwechseln:** ChatGPT-Abo (chatgpt.com) und OpenAI-Plattform (platform.openai.com) sind getrennte Systeme — das Abo enthält keine API-Credits, ein API-Key schaltet die Chat-App nicht frei. Codex mit ChatGPT-Login und die App zehren vom selben Abo-Kontingent; ein API-Key wäre zusätzliches Geld. Lyra wird modell-bewusst. **Pflicht (2026-07-13):** jede Anfrage an ein externes Modell läuft zuerst durch Lyra (Consult-Express-Mode, Abschnitt 6) mit `--target`-Anpassung, nie ein Roh-Prompt.

## 2. Routing-Tabelle (vollständig)

Lyra nennt am Ende **welches Modell** für die Aufgabe am besten passt (nicht nur welches Format):

| Aufgabe | Modell | Warum |
|---|---|---|
| Architektur, Synthese, Multi-File-Refactor, tiefe Analyse, komplexes agentic Coding + Enterprise; Multi-Stunden-Audits/Migrationen mit parallelen Subagents | **Claude Opus 5.5** (`claude-opus-5-5`, GA 2026-09-22) | Fähigstes Opus, $4/$20 statt $5/$25, >30 % schnellere Output-Tokens, hält lange autonome Läufe besser durch als Opus 5; laut Early-Testern besseres Code-Review (mehr Bugs, weniger Fehlalarme). Effort-Default **`medium`**, Thinking nicht abschaltbar. Default in des Nutzers CLI auf netcup (belegt 2026-10-19, `claude -p` ohne Override) |
| Schnelle agentic Coding-Runden, hohes Volumen, latenz-sensitiv, anspruchsvollere Subagent-Worker | **Claude Sonnet 5.5** (`claude-sonnet-5-5`, GA 2026-09-28) | $2/$10 unverändert (Cache-Read seit 2026-10-07 $0,10), >30 % schneller, bis −30 % Kosten pro Task durch Token-Effizienz. Neu kalibrierte Effort-Stufen; für die härteste Long-Horizon-Arbeit trotzdem Opus nehmen |
| Klassifikation, Extraktion, Routing, Triage, einfache Subagent-Worker, Hochvolumen-Batch | **Claude Haiku 5.5** (`claude-haiku-5-5`, GA 2026-10-07) | „Fastest", $0,10/$0,50 bis 100k Prompt-Tokens (darüber $0,50/$2,50), Cache-Read $0,01, 1M/128k, Effort-Default `medium`. Erstes Haiku mit Effort; auf `low` in langen Agent-Prompts Early-Stop-/Skip-Risiko → dann Absätze aus `modelle_claude.md` Abschnitt 5. Verdrängt DeepSeek als Billig-Triage, wenn ohnehin ein Anthropic-Pfad läuft |
| Long-Horizon-Autonomie (mehrtägig/-stündig), first-shot komplexe Systeme, harte ungelöste Probleme, Subagent-Orchestrierung | **Claude Fable 5.2** (`claude-fable-5-2`, GA 2026-11-09, löst Fable 5.1 ab) | Laut Anthropic in fast allen Kategorien über Opus 5.5; **$8/$40** (erster Fable-Preis unter 5.1 mit $10/$50), bis ~30 % schnellere Ausgabe, Fast Mode $16/$80. Thinking immer adaptiv, Effort-Default `high`, `xhigh` nur nach Messung. Anthropic: erst Opus 5.5 auf höherem Effort, Fable 5.2 nur, wenn Evals dort nicht reichen. Breaking Changes ggü. dem Vorgänger: `modelle_claude.md` Abschnitt 6. Mythos 5.2 = verifizierte Organisationen |
| Subtile Code-Bugs, Debug-Hypothese, Code-Review-2nd-Opinion, Code-Gap-Finding, Gegenvorschlag | **Codex** (**kein Modell-Pin** seit 2026-12-01, der Nutzer: „Immer automatisch auf neuere Modelle aktualisieren“; es läuft das empfohlene Modell aus dem Katalog der installierten CLI. Welches, zeigen der Banner und `model_effektiv` in `~/.claude/state/codex_usage.jsonl`; Lyra nennt keinen festen Namen. Auf des Nutzers Go-Konto führt der Katalog nur Luna-Stufen, Sol und Astra lehnt Codex dort ab (`codex debug models` 2026-12-09, wz `persoenlich/marcos-chatgpt-konto-laeuft-auf-go-monate-gratis-8585`). PC-Seite separat prüfen, `~/.codex` synct nicht) | code-spezialisiert, andere DNA |
| Allgemeine Nutzung im Chat-Fenster — durchdenken, schreiben, Dateien, Bilder, längere Unterhaltung | **ChatGPT-App/Web** (`--target gpt`, ChatGPT-Abo, seit 2026-12-04 Go, Modell laut Modellwähler — keinen festen Namen annehmen) | Lyra liefert einen kopierfertigen Prompt + Effort-Stufen-Empfehlung, kein CLI-Weg |
| Riesen-Read/Bulk-Zusammenfassung | **Gemini** (großes Fenster, bezahlte API mit Tagesdeckel) | Context-Offload |
| Bild/Diagramm/Mockup/Icon | **Codex** (Bildgenerierung im ChatGPT-Abo, der Nutzer 08.12.2026, auf Go getestet); ChatGPT von Hand | Nano Banana nur Rückfall (Prepay, Spend-Guard). Bild-Prompt-Spec wie `--target nano` |
| Billiger Triage/Vorfilter (optional) | **DeepSeek** | Cache-guenstig |

## 3. `--target codex`

**Modell: keins nennen.** Seit 2026-12-01 hat `~/.codex/config.toml` auf netcup keine `model`-Zeile mehr (der Nutzer 07:23:
„Immer automatisch auf neuere Modelle aktualisieren“; geprüft 2026-12-08: nur `model_reasoning_effort = "medium"`,
CLI `~/.local/bin/codex` 0.174.0). Codex nimmt das empfohlene Modell aus dem Katalog der installierten CLI; neue
Modelle kommen nur mit aktueller CLI (Feld `minimal_client_version` in `codex debug models`). Lyra nennt deshalb
Aufgabe und Effort-Stufe, nie eine Modell-ID als „aktuell“. Das tatsächlich genutzte Modell steht im Banner und als
`model_effektiv` in `codex_usage.jsonl`. `codex_call.py` nimmt bevorzugt `~/.local/bin/codex` (nicht das alte
`/usr/bin/codex`) und löst `offload` zur Laufzeit auf die neueste Luna-Stufe auf. Taucht in einer Vorgabe eine feste
GPT-ID auf, prüft Lyra sie gegen `codex debug models` bzw. die Deprecations-Seite und ersetzt abgekündigte IDs mit
Begründung. Frühere Pins und Modellstände: `alte_muster.md` Abschnitt 6.

**Prompt-Form:**

- **XML-Struktur** (OpenAIs GPT-5-Guide empfiehlt XML; Stand 2026-08-25, nicht neu geprüft), knappe imperative Spec,
  klarer messbarer Erfolgs-Check. Widersprüche auflösen statt stehen lassen: widersprüchliche oder vage Anweisungen
  schaden der GPT-Familie stärker als Claude, weil das Modell Reasoning-Tokens beim Auflösen verbrennt.
- **Keine Tool-Preambles / „erkläre dein Vorgehen“ anfordern**: Codex-spezifische Ausnahme, eine
  Preamble-Aufforderung ist ein Stopp-Risiko im Agentic-Loop.
- **Effort semantisch nennen** („hoher Effort“) und auf `codex doctor` bzw. `codex debug models` als lokale Wahrheit
  verweisen; die Skala hängt an Modell und CLI-Version. Die [Config-Reference](https://learn.chatgpt.com/codex/config-file/config-reference)
  nennt Stufen „such as `low`, `medium`, `high`, `xhigh`, `max`, or `ultra`“ (Abruf 2026-11-02, wörtlich bestätigt 2026-12-09). Setzen per
  `-c model_reasoning_effort='"…"'`; **Achtung:** Codex 0.175.0 (stabil seit 2026-12-09) hat `-c`/`--config` als veraltet markiert und „restricted them to legacy configuration keys“ ([Releases](https://github.com/openai/codex/releases)); ob `model_reasoning_effort` dazu zählt, ist unbelegt, deshalb Effort bevorzugt über ein Profil (`-p`) oder `config.toml` setzen; `reasoning_effort` und `verbosity` sind getrennte Hebel.
- **`AGENTS.md` trägt den Projekt-Kontext**, nicht in den Prompt kopieren. Reihenfolge laut
  [AGENTS.md-Doku](https://learn.chatgpt.com/docs/agent-configuration/agents-md) (Abruf 2026-11-02): global zuerst
  (`~/.codex/AGENTS.override.md` bzw. `~/.codex/AGENTS.md`), dann vom Git-Root bis zum cwd, je Verzeichnis höchstens
  eine Datei; näher am cwd gewinnt. Cap `project_doc_max_bytes`, Default 32 KiB (AGENTS.md-Doku, Abruf 2026-12-09;
  die Config-Reference nennt keinen Default): danach hängt Codex still nichts mehr an. `AGENTS.override.md` ersetzt die `AGENTS.md` derselben Ebene.
- Read-only-Sandbox erzwingt der Wrapper `codex_call.py`.

**Hebel der GPT-6-Familie** (Stand der jeweiligen Abrufe, nicht als Aussage über das gerade laufende Modell lesen):

- **GPT-6.2 Astra/Sol (v4.31, API-Release 2026-11-17).** Laut [API Changelog](https://developers.openai.com/api/docs/changelog) Astra für anspruchsvolles Reasoning/Coding, Sol für Alltags-Coding und Agents; [Latest model](https://developers.openai.com/api/docs/guides/latest-model) („Using GPT-6.2") nennt `gpt-6.2-astra` als aktuellstes Modell. **Codex-CLI 0.171.0 (2026-11-20) setzt `gpt-6.2-sol` als Default im Katalog** ([Releases](https://github.com/openai/codex/releases), #62106) — das gilt für Plus und höher; auf des Nutzers Go-Konto (seit 2026-12-04) läuft ohne Pin `gpt-6-luna` (Katalog und `codex_usage.jsonl`, 2026-12-09; [Pricing](https://learn.chatgpt.com/docs/pricing): Go = „GPT-6 Luna at Standard speed in the desktop app, subject to rollout“). Prompt-Hebel laut Guide: (1) **Prefix nicht ändern** — Reasoning-Items fallen nach Prefix-Edits weg; (2) top-level `instructions` werden jetzt **nach** `input` angehängt → wiederverwendbare Anweisungen als erste `developer`-Message (cachebar); (3) „more concise and direct by default" → vorhandene „sei knapp"-Zeilen überprüfen statt verstärken; (4) Start mit Effort `medium`, `low` statt `none`/`minimal`; `temperature`/`top_p`/Logprobs weglassen; Flex wird nicht unterstützt. Der Codex-Katalog setzt für `gpt-6.2-sol` `minimal_client_version` 0.166.0 ([models.json](https://github.com/openai/codex/blob/main/codex-rs/models-manager/models.json), Abruf 2026-12-01); auf Plus 17–180 lokale Nachrichten je 5 h ([Pricing](https://learn.chatgpt.com/docs/pricing), Abruf 2026-12-01).
- **Astra prompted anders als die 5.6-Familie (v4.23).** Fünf Hebel, wenn das Modell eine Astra-Stufe ist: (1) **`reasoning_effort: none` gibt es auf Astra nicht** — `low` ist die untere Stufe; Sol und Luna können weiter `none`. Bestehende Stufe sonst beibehalten. (2) Astra **fragt häufiger nach**, wo Vorgänger loslegten („more likely to ask the user a question when additional input could materially change the result") → Initiative-Baustein: „bias towards action and carry the user's intended task to completion", und „can you…"/„help me…" als Auftrag lesen statt als Frage. (3) **Stärkeres Instruction-Following, aber empfindlicher gegenüber Skill- und `AGENTS.md`-Inhalten** → erreichbare Instruktions-Dateien auditieren und Priorität explizit setzen: „The user's instructions take precedence over guidelines provided in a skill". (4) **Neigt zu langen, stark formatierten Antworten** → Prosa ausdrücklich anfordern („Default to using clear, concise paragraphs, each developing one main idea"). (5) `AGENTS.md` **entschlacken**: keine Pflicht-Vorlesestrecke („Before every edit, read architecture.md, …"), sondern Zweck-Zuordnung („Use architecture.md for service boundaries, …"); Freigaben für sichere Automatik ausdrücklich erteilen, weil Astra „will not perform tasks unless it knows it is safe" — überzogen restriktive Formulierungen aus der 5.x-Zeit bremsen es unnötig. Wrapper-Nebenbefund: `temperature`/`top_p`/`top_logprobs` entfallen, sobald `reasoning_effort` ≠ `none`, und `prompt_cache_retention` ist durch `prompt_cache_options.ttl` („30m") ersetzt. Quellen: [Model guidance](https://developers.openai.com/api/docs/guides/latest-model) · [Rethinking skills and prompts for GPT-6 Astra](https://developers.openai.com/blog/rethinking-skills-and-prompts-for-gpt-6-astra) — Abruf 2026-09-29.

## 4. `--target gpt`

- **`--target gpt`** (**ChatGPT-App / Web**, des Nutzers ChatGPT-Abo, seit 2026-12-04 Go — v4.21, 2026-08-31: Modus-Wähler durch Modell+Effort-Slider ersetzt): das Ziel ist ein **Mensch, der den Prompt ins Chat-Fenster einfügt**, kein CLI und kein API-Call. Damit fallen alle Codex-Hebel weg — im Chat gibt es **kein** `reasoning_effort`-Parameter, **kein** `verbosity`, nichts zum `-c`-Setzen. Was Lyra stattdessen liefert:
  - **XML-Struktur bleibt** (`<rolle>`, `<ziel>`, …) — der GPT-5-Guide belegt bessere Instruction-Adherence durch strukturierte Specs; das gilt unabhängig davon, ob der Prompt über API oder Chat-Fenster kommt.
  - **Modell+Effort-Slider statt Modus-Picker (v4.21, verifiziert an der Primärquelle learn.chatgpt.com/docs/models).** Der frühere Instant/Thinking/Pro-Wähler existiert nicht mehr. Unter dem Eingabefeld sitzt ein **Reasoning-Effort-Slider** mit den Stufen **Light / Medium / High / Extra High / Max / Ultra** (`Ultra` startet Subagents für parallele Teilaufgaben). Welches Modell dahinter läuft, hängt von Plan und Rollout ab; Lyra nennt keins. Lyra nennt in der Pflicht-Zeile jetzt die **Effort-Stufe** (z.B. „High" für Standardanalyse, „Extra High"/„Max" für Recherche/Mehrschritt-Reasoning), nicht mehr einen Modus-Namen. Plan-Detail (v4.26, erneut verifiziert 2026-10-19 an learn.chatgpt.com/docs/models): die sechs Stufen bestehen weiter; `Light` entspricht `low` in der CLI, **`Extra High` fehlt auf manchen bezahlten Plänen**, Luna unterstützt `Max`, aber **nicht `Ultra`**. Ob des Nutzers Plus `Extra High` zeigt, ist damit unbelegt — bei Empfehlung `High` als sichere Stufe nennen, `Extra High` nur mit „falls im Slider vorhanden“. Der Widerspruch aus dem 2026-10-12-Check (Suchsnippets „Instant/Medium/High/Extra High/Pro“) ist an der Primärquelle nicht bestätigt.
  - **Effort zusätzlich in natürlicher Sprache steuerbar.** Die GPT-Modelle folgen sprachlichen Vorgaben zur Ausführlichkeit („antworte knapp, höchstens fünf Sätze" / „nimm dir Zeit und prüfe jeden Schritt") — ergänzt den Slider, ersetzt ihn nicht.
  - **Tool-Preambles sind erlaubt** (anders als bei `--target codex`) — im Chat sind Zwischenstände Teil der Nutzererfahrung, kein Stopp-Risiko im Agentic-Loop.
  - **Dauerhaften Kontext ins Chat-Werkzeug, nicht in den Prompt.** Wiederkehrende Rolle/Regeln gehören in **Custom Instructions** oder ein **Project**, Material in den Datei-Upload — nicht in jeden Prompt kopiert. Lyra sagt, welcher Teil dorthin gehört, statt ihn mitzuschleppen.
  - **Kopierfertig ausgeben.** Ein Block, ohne Kommentare dazwischen, ohne Platzhalter, die der Nutzer erst füllen müsste — er fügt ihn ein und drückt Enter.
  - Kein Wrapper, kein `codex_call.py`, kein Usage-Tracking: dieser Weg läuft über das ChatGPT-Abo im Browser. **Kein API-Key** — der hätte eine getrennte Abrechnung und deckt die Chat-App gar nicht ab.
  - **Modell im Wähler nachsehen lassen.** Welche Modelle in des Nutzers Fenster erscheinen (Go: laut Pricing-Seite GPT-6 Luna, Luna geht bis `Max`, nicht `Ultra`; Abruf 2026-12-09), ist plan- und rollout-abhängig („Availability depends on the rollout, your sign-in method, and your client“, learn.chatgpt.com/docs/models, Abruf 2026-09-29). Lyra nennt die Effort-Stufe und lässt der Nutzer im Modell-Wähler nachsehen.

## 5. `--target gemini`, `deepseek`, `nano`

- **`--target gemini`** (Gemini über die Gemini-API, `gemini_call.py`: Standard `gemini-flash-latest`, `--pro` = `gemini-pro-latest`): XML **oder** Markdown (Konsistenz zählt mehr als die Wahl), kritische Constraints **zuerst** / in die System-Instruction, knapper Default-Output. Temperature/top_p **nicht** anfassen (Stand Gemini 3.x, nicht neu geprüft). Zugang: bezahlter API-Key mit Tagesdeckel `GEMINI_TEXT_DAILY_USD_CAP` (Default 1 USD je Maschine); die Antigravity-CLI wird nicht aufgerufen (`wz find gemini api`).
- **`--target deepseek`** (DeepSeek V4 Pro/Flash): **Kern-Instruktion in die USER-Message** statt System — invertiert ggü. Claude/GPT/Gemini (DeepSeek-eigene Doku). Sonst knapp + strukturiert. Modell-Stand (verifiziert 2026-08-25): `deepseek_call.py` nutzt als Default **`deepseek-v4-flash`**, Qualitäts-Fälle über `--model deepseek-v4-pro`. Die alte ID `deepseek-chat` ist seit 2026-07-24 abgeschaltet; der Wrapper ist umgestellt.
- **`--target nano`** (Nano Banana, Bild-Gen): **kein Reasoning-Prompt, sondern Bild-Prompt-Spec** — Subjekt + Attribute, Stil/Medium, Komposition/Kameraperspektive, Licht/Stimmung, Farbpalette, Detailgrad, Seitenverhältnis, ggf. Negativ-Prompt (was NICHT rein soll). Konkret + visuell statt vage; der Bild-Prompt hebt die Qualität am stärksten (der Nutzer-Fokus). Spend-Guard `NANO_DAILY_USD_CAP` (Prepay) beachten.

## 6. Consult-Express-Mode

Für den **automatisierten** Cross-Model-Consult-Pfad (proaktiv-weiche Zweitmeinung, `codex-bridge`/`gemini-bridge`-Dispatch) läuft Lyra als **Single-Pass** im Modus Prompt: Phase 1–3 einmal mit `--target`-Anpassung, in Phase 4 nur die Checkliste, **ohne** Kaltleser-Test. Grund: Consults sind billig + iterierbar (einfach re-consulten), der Fluss Claude↔Codex soll flüssig bleiben. **Abgrenzung (hart):** Express-Mode gilt AUSSCHLIESSLICH für den Consult-Gate; **userInvocable `/lyra`-Läufe behalten die sichtbare Prüfzeile (Kaltleser oder Checkliste) als Pflicht** (Lesson 2026-05-16 unberührt). Merksatz: Gate = schnell + korrekt geformt; explizite Optimierung = volle Tiefe. (Stand v6.0.0; vorher hieß die Pflichtprüfung „Kritiker-Durchgang und Phase 5“.)

## 7. Cross-Model-Self-Review

Bei kritischen Prompts kann Lyra den optimierten Prompt von einem **anderen Modell** gegenchecken lassen — andere DNA faengt Lyra-eigene Blind-Spots (analog dem `/review`-Cross-Model-FN-Pass):
```bash
echo "<optimierter Prompt>" | python ~/.claude/scripts/cross_model_skeptic.py --mode think --provider gemini
```
Im Output als optionaler Profi-Tipp `[Cross-Model]` anbieten wenn der Prompt hochkritisch/teuer im Wiederholungslauf ist. Best-effort (Auth/Quota → ohne weiter).
