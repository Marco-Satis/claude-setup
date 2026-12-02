#!/usr/bin/env python
"""PreToolUse Hook (Bash): Reminder bei git push wegen Token-Push-Verbot.

des Nutzers Universal Rule 4: 'Token-Push-Verbot bis Token-Rotation manuell
durchgefuehrt (siehe Discord_Bots PLAN)'.

Bisher passive Regel — Claude wurde dadurch nicht aktiv gestoppt. Dieser
Hook injiziert eine SystemMessage wenn `git push` ohne `--force` erkannt
wird (der existierende inline-Bash-Hook in settings.json blockt bereits
`git push --force` hart). Nicht-blockierend — der Nutzer kann explizit
bestaetigen dass Token-Rotation erledigt ist und dann nochmal pushen.
"""
import json
import re
import sys

# T-06: git-Global-Optionen vor dem Subkommando zulassen (git -C <dir> push,
# git -c k=v push, git --git-dir=<d> push, git --no-pager push ...), Argumente
# auch in Anfuehrungszeichen.
_ARG = r"(?:\"[^\"]*\"|'[^']*'|[^\s;&|]+)"
_GLOBAL_OPT = (r"(?:-[Cc]\s+" + _ARG
               + r"|--(?:git-dir|work-tree|namespace|exec-path|config-env|super-prefix)\s+" + _ARG
               + r"|--[\w-]+(?:=" + _ARG + r")?"
               + r"|-[pP])")
_GIT_PUSH = re.compile(r"\bgit(?:\s+" + _GLOBAL_OPT + r")*\s+push\b")


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        sys.exit(0)

    tool_name = data.get("tool_name", "")
    if tool_name not in ("Bash", "Monitor"):
        sys.exit(0)

    ti = data.get("tool_input") or {}
    if not isinstance(ti, dict):
        sys.exit(0)
    # Monitor: Schema unbelegt -> alle String-Felder pruefen
    cmd = str(ti.get("command") or "") or " ".join(v for v in ti.values() if isinstance(v, str))

    # T-06: JEDER Push fragt nach, auch mit -f/--force/--dry-run. Die alten Ausnahmen
    # galten fuer den ganzen Befehl ('rm -f x && git push' blieb stumm). Ein deny aus
    # settings.json/anderem Hook bleibt staerker als dieses ask.
    if not _GIT_PUSH.search(cmd):
        sys.exit(0)

    msg = (
        "[TOKEN-PUSH-REMINDER] git push erkannt: "
        f"`{cmd[:120]}{'...' if len(cmd) > 120 else ''}`\n"
        "Universal Rule 4: 'Token-Push-Verbot bis Token-Rotation manuell durchgefuehrt'. "
        "Vor dem Push pruefen:\n"
        " 1. Token-Rotation in Discord Developer Portal erledigt?\n"
        " 2. .env nicht im commit (`git diff --staged --name-only` checken)?\n"
        " 3. `detect-secrets-hook` gelaufen (kein hardcoded Token im Diff)?\n"
        "Falls alles geklaert: der Nutzer im Chat explizit bestaetigen und Push wiederholen."
    )
    # T-06: Rueckfrage statt Hinweis; T-33: additionalContext erreicht das Modell
    print(json.dumps({"systemMessage": msg, "hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": "ask",
        "permissionDecisionReason": msg, "additionalContext": msg}}))


if __name__ == "__main__":
    main()
