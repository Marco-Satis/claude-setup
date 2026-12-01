# Setup-Konsistenz über alle Projekte (Global Rule)

> der Nutzer-Entscheid 2026-11-11: „Ich will eine durchgehende Konsistenz meines Setups in allen Projekten.“
> Anlass: Nach der Umstellung auf ein Gedächtnis (27.10.) verwiesen Projekt-CLAUDE.md weiter auf
> Datei-Memories und auf mcp als „semantische Memory mit allen Sessions“.

## Kernregel

1. **Gemeinsames gehört nicht in Projekt-CLAUDE.md.** Regeln, die für alle Projekte gelten, stehen in
   `~/.claude/rules/` (synct PC↔netcup; Gedächtnis und universelle Regeln in `kern.md`) bzw. in der globalen `CLAUDE.md`
   der Maschine. Eine Projekt-CLAUDE.md enthält nur Projektspezifisches und verweist sonst auf `wz find` oder die Rule.
2. **Überholte Aussagen zieht „Setup Server“ überall nach** (Drift-Muster, `claude_md_konsistenz.py`, wöchentliche
   Kontrolle; Ablauf in `~/projects/Skills_&_Co/CLAUDE.md` und `ZENTRALE_HANDBUCH.md`). Andere Sessions melden veraltete
   Setup-Aussagen dorthin.
