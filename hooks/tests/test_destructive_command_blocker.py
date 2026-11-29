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
import os
import subprocess
import sys

import pytest

HOOK = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    "destructive_command_blocker.py")
HOME = os.path.expanduser("~")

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
    "rm -rf " + HOME + "/.claude",
    "rm -rf " + HOME + "/projects/*",
    "rm -rf " + HOME + "/n8n_stack/",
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
    "rm -rf " + HOME + "/projects/x/node_modules",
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
