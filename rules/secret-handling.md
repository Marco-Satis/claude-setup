# Secret-Handling (Global Rule)

## Grundsätze
- `.env`-Dateien **nie in git** (`.gitignore`: `config/.env*`), Rechte 600, Pre-Commit-Check mit detect-secrets
  (`detect-secrets scan --baseline .secrets.baseline`, `git diff --staged | detect-secrets-hook`).
- Tokens aus der Umgebung bzw. dem Config-Helper des Projekts lesen (z. B. `get_env(...)` aus `utils.config`), nie hart kodieren.
- **Token-Werte nie in Logs:** nur Länge oder Hash (`Token loaded (length: …)`); Logs (journald, `*.log`) immer Hash + Kürzung.
- Token in Code, Kommentar, URL oder Befehl sperrt `secret_write_guard.py`, Token im Chat meldet `secret_leak_detector.py`;
  `.env` nie per Mail/Chat teilen, nie vor der Token-Rotation pushen. Server-Secrets auf netcup gehören nach
  `~/.claude/secrets/<datei>.env` (600, synct nicht).

## Token im Chat gepostet (Lesson 2026-05-16)

der Nutzer postete versehentlich seinen Anthropic-API-Key im Claude-Chat; der Key lag danach in mindestens 4 Persistenz-Schichten
(Transcript-JSONL, PreCompact-Backup, Anthropic-Server-Logs, ggf. Hook-Logs). Lehre: aktive Durchsetzung statt Doku-Hoffnung.
- `~/.claude/hooks/secret_leak_detector.py` (UserPromptSubmit) erkennt Anthropic-, OpenAI-, GitHub-, Discord-, AWS-, Slack-
  und Google-Keys, loggt nur Pattern-Name + Hash nach `~/.claude/lessons/leaks.jsonl` und blockt nicht; Claude verwendet
  den Wert nicht weiter.
- **Wenn ein Leak passiert:**
  1. SOFORT in der jeweiligen Console (Anthropic / GitHub / Discord / AI Studio) den Key revoken
  2. Neuen Key mit anderem Namen erzeugen
  3. Sicher setzen: am PC per Read-Host-Weg als Benutzer-Umgebungsvariable (wz `ki-werkzeuge/api-key-am-pc-als-benutzer-umgebungsvariable-c9a4`),
     auf netcup als Datei unter `~/.claude/secrets/` (von der Nutzer geschrieben)
  4. Optional: Transcript-File (`~/.claude/projects/<project>/<session>.jsonl`) auf `[REDACTED]` patchen oder löschen
  5. Optional: PreCompact-Backups (`~/.claude/backups/`) ebenso prüfen

## Multi-AI-Keys & Creds
Gemini-, Codex- und Nano-Banana-Zugänge gehören in KeePass (`Vault.kdbx`), nie in git, Chat oder Repo. Orte,
Leak-Weg und Spend-Guard: wz `ki-werkzeuge/multi-ai-zugangsdaten-orte-fuer-gemini-oauth-3c4d`.

## Nur Discord_Bots (zieht um)
> Umzug beschlossen (der Nutzer 01.12.2026, Regel-Audit): in die Rules von Discord_Bots, Auftrag
> `~/projects/Skills_&_Co/SETUP_SPIEGEL/AUFTRAG_DISCORD_SECRET_REGELN_2026-12-01.md`. Bis zur Rückmeldung gilt dieser Abschnitt.
- **Token-Rotation:** Bot offline (`systemctl stop discord-bot-*`), Token im Discord Developer Portal regenerieren, neu in
  `.env`, Bot starten, Discord-Audit-Logs für das Exposure-Fenster prüfen.
- **Git-History nach Leak:** `git filter-repo --path config/.env.new --invert-paths`, danach `git push --force-with-lease`,
  nur nach der Token-Rotation.
- **Spieler-Namen in Logs:** `hashlib.sha256(name.encode()).hexdigest()[:8]`, dazu höchstens die ersten 3 Zeichen (`name[:3]***`).
- **Audit-Log-DB:** Klartext in der DB-Datei mit Rechten 600 ist ok (DSGVO-Audit-Trail).
