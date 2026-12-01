# Kern: Gedächtnis und universelle Regeln (Global Rule)

> Gemeinsamer Teil der globalen `CLAUDE.md` von PC und netcup, seit 01.12.2026 hier (Regel-Audit, der Nutzer 07:47).
> Die Datei synct; beide `CLAUDE.md` verweisen nur noch hierher und führen nur Maschinen-Eigenes.

## Gedächtnis
- **Kanonischer Store: mcp-memory-service** (netcup lokal :8000, PC über Tailscale). Tools `mcp__memory__*` bevorzugen. Bei Widerspruch zwischen mcp und einer Datei-Memory unter `~/.claude/projects/` gewinnt **mcp**.
- **Übergang bis Stichtag L:** Kanonisch bleibt mcp-memory-service. Neues dauerhaftes Wissen (Port, Pfad, Flag, Version, Entscheidung) legst du mit `wz neu` an; Setup-Änderungen (`setup-change`) speicherst du bis zur Abnahme von Phase 5 wie unten beschrieben in mcp, danach mit `wz neu --tag setup-change` (wz legt bis L-PC selbst eine Kopie für mcp ab). Detailwerte schlägst du zuerst mit `wz find` nach. Weicht ein mcp-Treffer von einem `wz`-Treffer ab, entscheidet die Quelle (Code, Config, Log); ohne Prüfung gilt der `wz`-Eintrag. Nenne die Abweichung in einer Zeile.
- **Ein Gedächtnis-System (der Nutzer 2026-10-27):** Keine Datei-Memories mehr. Die native Auto-Memory ist aus (`autoMemoryEnabled: false`); unter `~/.claude/projects/<slug>/memory/` wird nichts Neues geschrieben, auch nicht auf „merk dir“. Dauerhaftes geht per `wz neu` in den Wissensspeicher (bis Stichtag L zusätzlich `setup-change` in mcp, siehe oben). Bestehende Dateien sind Altbestand: über `wz find` durchsuchbar, Inhalte in `wz` übernommen. Chat-Apps (claude.ai, ChatGPT) merken über den Connector `wissen_merken`, nicht über ihr eingebautes Gedächtnis.
- `global`-Tag für cross-project Erkenntnisse; vor Write per `memory_search` Dubletten prüfen (Update statt Create).
- **`setup-change`-Tag (Pflicht seit 2026-07-21):** Jede Session, die das Setup ändert (Skills, Hooks, Agents, Rules, settings.json, Services, RC-Config), speichert dazu sofort eine mcp-Memory mit Tag `setup-change` (+ `global` wenn cross-project): 1–3 Sätze, was + wo. Konsument: Hook `memory_delta_watch.py` pusht das mid-session in alle laufenden Sessions (PC + Server).

## Universelle Regeln
1. **Backup vor Edit:** Edit/Write sichert der Hook `auto_backup.py` (Dateien ohne git, `<datei>.bak.auto.<ts>`, höchstens eine je Stunde). Manuell nur bei Bash-Edits (`sed -i`, Skripte) oder für einen benannten Rückweg: `cp -a <datei> <datei>.bak.<tag>.$(date +%s)`. Aufbewahrung höchstens 2 je Datei, 14 Tage: [backup-aufbewahrung](backup-aufbewahrung.md).
2. **Recall-First bei Setup/Infra** (2026-07-21): vor Arbeit an Setup-Themen (Skills/Hooks/Agents/Services/RC/Memory-Service) Pflicht-`memory_search` zum Topic mit `time_expr: "last 7 days"` — andere Sessions (auch der Windows-PC) ändern das Setup parallel.
3. **Classifier-Blocks im Auto-Mode** (2026-07-21): erst legitime Tool-Alternative versuchen (z.B. Read+Write statt Shell-cp); hilft das nicht, der Nutzer um temporäre Umstellung auf Accept Edits bitten (sein manueller Wechsel = Freigabe). Blocks mit Sicherheits-/Provenance-Begründung erst erklären — der Nutzer entscheidet. Nie böswillig umgehen.
4. Keine Secrets/Tokens in Chat, Logs oder Repos; auf netcup Server-Secrets via `set -a; . ~/mcp-memory/mcp.env; set +a`.
5. **Keine Personen-Namen/persönlichen Infos Dritter** in geteilten Artefakten/Showcases — generisch formulieren.
6. **Always-Read-Never-Guess:** Pfade, Funktionsnamen, API-Routen, Ports und Versionen nicht raten, sondern an der Quelle lesen (Code, Config, `wz find`).
7. **Zwei-Maschinen-Pflicht:** Nach jedem Setup-Fix in einer Zeile sagen, ob die andere Maschine (PC bzw. netcup) betroffen ist und was dort fehlt. Gesyncter Code beweist keine Wirksamkeit: `settings.json`, Cron/Windows-Aufgaben, `~/.codex/` und `secrets/` syncen nicht (wz `setup/gesyncter-code-belegt-keine-wirksamkeit-mcp-log-e561`).
