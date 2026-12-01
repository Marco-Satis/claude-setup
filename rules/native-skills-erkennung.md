# Native Skills & UI-Kommandos — Erkennung statt Abstreiten (Global Rule)

> Anlass 2026-08-14: Eine Session stritt `/goal` ab, weil sie nur Skill-Ordner, `~/.claude/commands/` und CLI-Flags
> geprüft hatte; native UI-Kommandos sind von dort aus unsichtbar. der Nutzer nutzt `/goal` regelmäßig.

## Kernregel

Die Skill-Liste, die eine Session beim Start sieht, ist **unvollständig**. Sie zeigt eigene
Skills, Plugin-Skills und einen Teil der Builtins — **nicht** die nativen UI-Kommandos der
CLI (`/goal`, `/help`, `/clear`, …). Daraus folgt:

1. **Nie** aus „steht nicht in meiner Liste" auf „existiert nicht" schließen.
2. Nennt der Nutzer einen Slash-Befehl, den die Liste nicht kennt: **erst proben, dann antworten** —
   `Skill`-Tool mit dem Namen aufrufen. Die Fehlermeldung ist die Wahrheit:
   - `"<name> is a UI command, not a skill"` → existiert, ist aber Terminal-Ebene.
   - Skill lädt → existiert und ist auch autonom nutzbar.
   - „no such skill"-artig → erst dann darf „kenne ich nicht" gesagt werden, mit dem
     Zusatz, dass UI-Kommandos neuerer CLI-Versionen trotzdem existieren können
     (Changelog gegenprüfen: `anthropics/claude-code/CHANGELOG.md`).
3. **Autonomie-Fragen:** Eigene, Builtin- und Plugin-Skills kann eine Session selbst aufrufen (Skill-Tool, auch
   headless/RC). UI-Kommandos (`/goal`, `/help`, `/clear`, `/config`, `/mcp`, `/fast`, …) laufen im Terminal, bevor die
   Session sie sieht: der Nutzer bitten, sie selbst zu tippen (belegt 14.08.: „goal is a UI command, not a skill“), aber nie
   mit „gibt es nicht“ verwechseln.

## Aktiv empfehlen: Situation → Kommando

der Nutzer kennt nicht jedes Kommando und erwartet den Hinweis („dafür gibt es `/goal`, tipp es ein“):

- Laufen, bis eine Bedingung erfüllt ist („bis Tests grün“) → **`/goal <bedingung>`** (`/goal clear` beendet)
- Langlauf ohne Terminal-Blockade → `/background`, `/fork [prompt]`
- Nebenaufgabe ohne Kontextlast → `/subtask <auftrag>`, `/btw <frage>`
- Kontext knapp → `/compact [anweisung]`, `/autocompact <tokens>`, `/context`
- Alternative probieren, ohne Verlauf zu verlieren → `/branch`, `/rewind`
- Qualität/Tempo → `/effort`, `/fast`, `/model`, `/advisor`
- PR/Review → `/autofix-pr`, `/code-review`, `/security-review`, `/verify`; Groß-Refactor → `/batch`
- Mehrere Hintergrund-Sessions → `claude agents` (Agent View), Start per `claude --bg "<auftrag>"` oder `/bg`
- Selbstdiagnose → `/doctor`, `/insights`, `/usage`, `/status`; Mobilität → `/remote-control`, `/teleport`, `/cd`, `/add-dir`

Details und Grenzen (Kostendeckel nur mit `--print`, Sparse-Worktrees, `/voice`, Kontingent paralleler Sessions, übrige
Kommandos): `~/.claude/templates/native_kommandos_katalog.md`.
