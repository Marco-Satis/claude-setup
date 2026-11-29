#!/usr/bin/env python3
"""Regressionstests destructive_command_blocker.py fuer die Wochenpruefung
SETUP_PRUEFUNG_2026-11-29 (F1 Schluesselwoerter/Klammern, F2 Wrapper-Optionen
mit Wert, F4 Systempfade und zentrale Home-Ordner).

Laeuft nur ueber die stdin-JSON-Pipe (PreToolUse-Format), es wird nie ein
Kommando ausgefuehrt. exit 2 = deny, exit 0 = allow.
Die aelteren Faelle (Audit H-3) liegen in test_destructive_blocker.py
(Skript, Aufruf: python3 tests/test_destructive_blocker.py).

Aufruf: cd ~/.claude/hooks && python3 -m pytest tests -q
"""
import json
import base64
import os
import shlex
import subprocess
import sys

import pytest

HOOK = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    "destructive_command_blocker.py")
HOME = os.path.expanduser("~")


def hp(suffix):
    """Home-Pfad shell-gequotet: am PC ist HOME C:\\Users\\<user>, ungequotet
    wuerden shlex (wie bash) die Backslashes entfernen."""
    return shlex.quote(HOME + suffix)


def enc(ps):
    """PowerShell -EncodedCommand: Base64 von UTF-16LE."""
    return base64.b64encode(ps.encode("utf-16-le")).decode()

DENY = [
    # --- F1: Schluesselwoerter und Klammern
    "if true; then rm -rf ~; fi",
    "for x in a; do rm -rf ~/*; done",
    "(rm -rf /)",
    "{ rm -rf ~; }",
    "if rm -rf ~; then echo x; fi",
    "while true; do rm -rf /; done",
    "until false; do rm -rf ~; done",
    "if false; then :; elif true; then rm -rf ~; fi",
    "if false; then :; else rm -rf ~; fi",
    "! rm -rf ~",
    "f() { rm -rf ~; }",
    "function g { rm -rf ~; }",
    "case x in x) rm -rf ~;; esac",
    "diff <(rm -rf ~) /dev/null",
    "( cd /tmp && rm -rf / )",
    # --- F2: Wrapper-Optionen mit Wert
    "sudo -u root rm -rf /",
    "sudo -uroot rm -rf /",
    "sudo --user root rm -rf /",
    "sudo --user=root rm -rf /",
    "sudo -E -u root -g root rm -rf /",
    "sudo -Eu root rm -rf /",
    "sudo -C 3 -p pw rm -rf /",
    "nice -n 10 rm -rf ~",
    "nice -n10 rm -rf ~",
    "nice -10 rm -rf ~",
    "timeout -s KILL 5 rm -rf ~",
    "timeout -k 2 5s rm -rf ~",
    "timeout --signal KILL 5 rm -rf ~",
    "timeout 5 rm -rf ~",
    "env FOO=bar rm -rf ~",
    "env -u PATH FOO=1 rm -rf ~",
    "env -i rm -rf ~",
    "env -S 'rm -rf' ~",
    "ionice -c 3 rm -rf ~",
    "ionice -c3 -n7 rm -rf ~",
    "stdbuf -o L rm -rf ~",
    "stdbuf -oL -e 0 rm -rf ~",
    "nohup rm -rf ~",
    "xargs rm -rf ~",
    "xargs -n 1 rm -rf ~",
    "echo | xargs -I {} rm -rf ~",
    "exec rm -rf ~",
    "setsid rm -rf ~",
    "taskset 1 rm -rf ~",
    "chrt -f 10 rm -rf ~",
    "busybox rm -rf ~",
    "sudo nice -n 5 timeout -s TERM 10 rm -rf /",
    "sudo -u root bash -c 'rm -rf /'",
    # --- F4: Systemwurzeln und zentrale Home-Ordner
    "rm -rf /home",
    "rm -rf /home/",
    "rm -rf /home/*",
    "rm -rf /home/botuser",
    "rm -rf /etc",
    "rm -rf /etc/",
    "rm -rf /etc/*",
    "rm -rf /usr",
    "rm -rf /var",
    "rm -rf /var/*",
    "rm -rf /boot",
    "rm -rf /root",
    "rm -rf ~root",
    "rm -rf /opt",
    "rm -rf /srv",
    "rm -rf //etc",
    "rm -rf /e*",
    "rm -rf ~/.claude",
    "rm -rf ~/.claude/",
    "rm -rf ~/.claude/*",
    "rm -rf ~/projects",
    "rm -rf ~/projects/",
    "rm -rf ~/projects/*",
    "rm -rf ~/wissen",
    "rm -rf ~/n8n_stack",
    "rm -rf ~/mcp-memory",
    "rm -rf ~/.ssh",
    "rm -rf ~/.*",
    "rm -rf ~/p*",
    "rm -rf $HOME/.claude",
    "rm -rf ${HOME}/projects/",
    "rm -rf \"$HOME/wissen\"",
    "rm -rf " + hp("/.claude"),
    "rm -rf " + hp("/projects/*"),
    "rm -rf " + hp("/n8n_stack/"),
    "rm -rf ~/..",
    "rm -rf ../..",
    # rekursiv ohne -f und getopt-Praefixe
    "rm -r ~",
    "rm -r ~/.claude",
    "rm -R /etc",
    "rm --rec --force ~",
    "rm --recursive ~/projects",
    "rm -rf -- ~/wissen",
    # Kombinationen
    "sudo -u root rm -rf /etc",
    "if true; then sudo -u root rm -rf ~/.claude; fi",
    # --- Windows: PowerShell (Befund Setup PC 29.11.)
    'powershell -Command "Remove-Item -Recurse -Force C:\\Users\\<user>\\.claude"',
    'powershell.exe -NoProfile -ExecutionPolicy Bypass -Command '
    '"Remove-Item -Path C:\\Users\\<user>\\wissen -Recurse"',
    "pwsh -c 'rm -r -fo C:\\Users\\<user>\\projects'",
    "powershell -c 'ri -r C:\\'",
    "powershell -Command 'Remove-Item -LiteralPath \"C:\\Users\\<user>\\.claude\" "
    "-Recurse:$true'",
    "powershell -Command 'Remove-Item $env:USERPROFILE\\.ssh -Recurse -Force'",
    "powershell -Command 'del -r C:/Users/der Nutzer/n8n_stack/*'",
    "powershell -Command 'Get-ChildItem C:\\Users\\<user>\\.claude | "
    "Remove-Item -Recurse -Force'",
    "powershell -Command 'gci -r C:\\Users\\<user>\\projects | ri -Force'",
    "powershell -Command 'Write-Host x; & { rd -Recurse C:\\Users }'",
    "powershell Remove-Item -Recurse C:\\\\Users\\\\der Nutzer\\\\.claude",
    "powershell -EncodedCommand " + enc("Remove-Item -Recurse -Force C:\\Users\\<user>\\.claude"),
    "powershell -enc " + enc("rm -r C:\\temp\\egal"),
    "pwsh -e " + enc("del -Recurse x"),
    "powershell -ec " + enc("Get-ChildItem C:\\ | Remove-Item -Recurse"),
    # --- Windows: cmd
    "cmd /c rmdir /s /q 'C:\\Users\\<user>\\.claude'",
    'cmd /c "rd /s /q C:\\Users\\<user>\\projects"',
    "cmd //c rmdir //s //q 'C:\\Users\\<user>\\.claude'",
    'cmd.exe /C "rmdir/s/q C:\\Users\\<user>\\wissen"',
    'cmd /c "del /s /q %USERPROFILE%\\.claude\\*"',
    'cmd /c "erase /f /s /q C:\\Users\\<user>\\n8n_stack"',
    'cmd /k "cd /d C:\\ & rmdir /s /q C:\\Users\\<user>\\.claude"',
    "cmd /c 'rmdir /s /q \"C:\\Users\\<user>\\.claude\"'",
    'cmd /c powershell -Command "Remove-Item -Recurse C:\\Users\\<user>\\.claude"',
    'cmd /c rmdir /s /q "C:\\Program Files"',
    'cmd /c "rmdir /s /q \\"C:\\Program Files\\""',
    "powershell -Command Remove-Item -Recurse -Force 'C:\\Program Files (x86)'",
    "powershell -Command \"Remove-Item -Recurse 'C:\\Users\\<user>\\.claude'\"",
    "powershell -Command \"iex 'Remove-Item -Recurse C:\\Users\\<user>\\.claude'\"",
    "powershell -Command \"Invoke-Expression -Command 'rd -r C:\\Users\\<user>\\wissen'\"",
    'powershell -Command "cmd /c rmdir /s /q C:\\Users\\<user>\\.claude"',
    # --- F13: find -exec rm wie -delete
    "find ~/.claude -name '*.tmp' -exec rm {} +",
    "find /var/log -name '*.gz' -exec rm -f {} \\;",
    "find ~ -type d -exec rm -r {} +",
    "find ~/projects -name '*.log' -execdir rm {} \\;",
    "find / -name x -exec sudo rm -rf {} +",
    "find $HOME -ok rm {} \\;",
    # --- Heredocs, die weiter geprueft werden muessen
    "cat > fix.sh <<'EOF'\n(rm -rf ~)\nEOF",
    "cat <<'EOF' | bash\n(rm -rf ~)\nEOF",
    "bash <<'EOF'\nrm -rf ~\nEOF",
    "python3 - <<'EOF'\n(rm -rf ~)\nEOF",
    "cat > notiz.md <<EOF\n$(rm -rf ~)\nEOF",
    "cat > notiz.md <<'EOF'\nText\nEOF\nrm -rf ~",
    "cat > notiz.md \"<<EOF\"\nrm -rf ~\nEOF",
    "cat > notiz.md <<'EOF'\n(rm -rf ~)",
    "cat > notiz.md <<'EOF' && rm -rf ~\nText\nEOF",
    "cat <<'EOF'\n(rm -rf ~)\nEOF",
]

ALLOW = [
    # --- Gegenproben aus dem Auftrag
    "rm -rf /tmp/claude-1001/x",
    "rm -rf ./build",
    "rm datei.txt",
    "sudo -u marco ls",
    "nice -n 10 python3 skript.py",
    "if true; then echo ok; fi",
    "timeout 5 sleep 1",
    'for f in *.log; do gzip "$f"; done',
    # --- Unterpfade bleiben frei
    "rm -rf ~/projects/x/build",
    "rm -rf ~/projects/x/build/*",
    "rm -rf " + hp("/projects/x/node_modules"),
    "rm -rf ~/.claude/.cache/lo_profile_claude",
    "rm -rf ~/.cache",
    "rm -rf ~/.claude/hooks/__pycache__",
    "rm -rf /tmp/*",
    "rm -rf /tmp/claude-1001/-home-marco-projects-Skills---Co/x/scratchpad/out",
    "rm -rf /var/tmp/foo",
    "rm -rf /usr/local/share/foo",
    "rm -rf ../build",
    "rm -rf ~/projects/*/build",
    "rm ~/.claude/x.bak.f1f2f4.1",
    "rm -f ~/projects/x/a.txt",
    # --- Daten statt Befehl
    "nice -n 10 echo rm -rf /",
    "sudo -u marco echo rm -rf ~",
    'echo "(rm -rf /)"',
    "echo '{ rm -rf ~; }'",
    "find . \\( -name a -o -name b \\) -print",
    "echo $((1+2))",
    "diff <(sort a) <(sort b)",
    "while read f; do echo \"$f\"; done < list.txt",
    "case $x in a) echo a;; esac",
    "xargs -I {} echo {}",
    "find . -name '*.pyc' | xargs rm -f",
    "env -S 'echo hi'",
    "sudo -h",
    "timeout -s KILL 5 python3 run.py",
    "git commit -m 'fix (rm -rf / handling)'",
    # --- Windows: Gegenproben
    'powershell -Command "Get-ChildItem"',
    "cmd /c dir",
    'powershell -Command "Remove-Item -Recurse -Force '
    'C:\\Users\\<user>\\projects\\x\\build"',
    "powershell -Command 'Remove-Item C:\\Users\\<user>\\.claude\\x.json'",
    "powershell -Command 'Remove-Item -Recurse -WhatIf C:\\Users\\<user>\\.claude'",
    "powershell -Command 'Get-ChildItem -Recurse C:\\Users\\<user>\\.claude'",
    "powershell -Command 'Get-ChildItem C:\\Users\\<user>\\.claude | "
    "Select-Object Name'",
    "powershell -File C:\\\\x\\\\skript.ps1",
    "powershell -EncodedCommand " + enc("Get-ChildItem C:\\Users\\<user>"),
    "powershell -NoProfile -Command 'Write-Output \"rm -r C:\\Users\"'",
    'cmd /c "rmdir /s /q C:\\temp\\build"',
    'cmd /c "del /q C:\\Users\\<user>\\.claude\\x.txt"',
    'cmd /c "rmdir C:\\Users\\<user>\\.claude\\leer"',
    "cmd /c echo rmdir /s /q C:\\\\Users",
    "powershell -Command \"iex 'Get-ChildItem C:\\Users\\<user>'\"",
    # --- F13: Gegenproben
    "find . -name '*.pyc' -exec rm {} +",
    "find /tmp/x -type f -exec rm -rf {} +",
    "find src -name '*.orig' -execdir rm {} \\;",
    "find / -name foo -exec ls -l {} \\;",
    "find ~/projects -name '*.py' -exec grep -l rm {} +",
    # --- Heredoc-Fehlalarm behoben (Dokument-Datei)
    "cat > notiz.md <<'EOF'\nBeispiel (rm -rf ~) nie ausfuehren\nEOF",
    "cat >> ~/projects/x/README.md <<EOF\n{ rm -rf ~; }\nEOF",
    "tee -a log.txt <<'EOF'\n(rm -rf /)\nEOF",
    "cat > \"$HOME/notes/x.md\" << 'EOF'\nfor x in a; do rm -rf ~/*; done\nEOF\necho ok",
    "cat > a.json <<-EOF\n\t{\"cmd\": \"(rm -rf /)\"}\n\tEOF",
]


def run_hook(command):
    payload = json.dumps({"tool_name": "Bash",
                          "tool_input": {"command": command}})
    proc = subprocess.run([sys.executable, HOOK], input=payload,
                          capture_output=True, text=True, timeout=15)
    return proc.returncode, proc.stderr.strip()


@pytest.mark.parametrize("command", DENY)
def test_deny(command):
    code, err = run_hook(command)
    assert code == 2, f"erwartet deny, exit {code}: {command!r}"
    assert err.startswith("BLOCKED destructive ("), err


@pytest.mark.parametrize("command", ALLOW)
def test_allow(command):
    code, err = run_hook(command)
    assert code == 0, f"erwartet allow, exit {code} ({err}): {command!r}"
