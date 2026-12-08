# Gamebot-Regeln: Verweis (Global Rule)

> Umzug abgeschlossen 08.12.2026 (der Nutzer-Beschluss 01.12., Regel-Audit; Beleg Bot_Core 10:11 mit Zeilen 100–148 aus
> `C:\Users\<user>\Games\CLAUDE.md` v2.4). Maßgeblich ist jetzt die Games-CLAUDE.md, sie lädt in allen Bot-Sessions.

Kurzfassung für Sessions außerhalb von Games:
- Das geteilte Bot-Grundgerüst heißt `C:\Users\<user>\Games\_botcore\` (nicht `gamebot_core/`). Ändern darf es nur die
  Session „Bot_Core“; Bot-Sessions melden Bedarf dorthin.
- Vor dem Bau eines Bot-Helpers: `memory_search` mit Tag `gamebot-framework` und `_botcore/` durchsuchen (Reuse-first).
- Neustart-Konsens, Ersatz-OK, Fixes bündeln, Meldeweg über Bot_Core: `Games/CLAUDE.md`, Abschnitte „Reuse-first“,
  „Bot-Neustarts im Konsens“, „Meldeweg und Verwaltung“.
