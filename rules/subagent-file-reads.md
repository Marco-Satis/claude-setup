# Subagent-Datei-Reads (Global Rule)

Datei-Inhalte nur über das `Read`-Tool (Suche: `Grep`/`Glob`), nie per Shell (`cat`, `head`, `tail`, `sed -n '…p'`,
`awk '{print}'`, `Get-Content`): das triggert des Nutzers Security-Flag (p-a52a0b0780). `enforce_read_tool.py` blockt es seit v2
auch in Befehlsketten; Pipes hinter echten Befehlen und `sed -i` bleiben erlaubt.

## Für Dispatch-Prompts
Jeder Reviewer-/Audit-Subagent-Prompt enthält die Zeile:
> Datei-Inhalte NUR via Read-Tool lesen (nie Get-Content/cat/head/tail/sed/awk via Bash/PowerShell) — sonst Security-Flag.
