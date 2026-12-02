"""Regressionstests Setup-Guard-Patches 02.12.2026 (T-01, T-08, T-03, T-05).

Quelle: Skills_&_Co/AKTION_2026-12/sessions/zentrale/setup_guard_patches2.md
"""
import pytest

from test_destructive_command_blocker import run_hook

# P1: T-01 Kommentar mit Apostroph, T-08 Backslash-Zeilenfortsetzung
P1_DENY = [
    "# it's a note\nrm -rf ~\n# that's all",
    "echo start # don't\nrm -rf ~/.claude\n# isn't it",
    "rm \\\n-rf ~",
    "rm -rf \\\n~",
    "find ~ \\\n-delete",
]
P1_ALLOW = [
    "git commit -m \"der Nutzer's fix\"",
    "git commit -m 'fix: don'\\''t break'",
    "git commit -m \"fix #12: it's done\"",
    "cd ~/projects/x && git status",
    "cat > notiz.md <<'EOF'\nit's # fine\nrm -rf ~ nur als Text\nEOF",
    "python3 - <<'EOF'\nprint('ok')  # it's fine\nEOF",
    "echo ${#arr[@]} # Anzahl",
    "curl -s https://example.org/#anchor",
    "echo a \\\nb",
    "rm -rf ./build \\\n  ./dist",
]

# P2: T-03 cd-Ziel verfolgen
P2_DENY = [
    "cd ~ && find . -delete",
    "cd && find . -name x -delete",
    "cd ~ && rm -rf projects",
    "cd ~/projects && rm -rf *",
    "cd $HOME/.claude && rm -rf ./*",
    "cd / && rm -rf etc",
    "cd ~/projects/x && cd ../.. && rm -rf *",
]
P2_ALLOW = [
    "cd ~/projects/x && rm -rf build",
    "cd ~/projects/x && rm -rf ./node_modules",
    "cd ~/projects/x && find . -name '*.pyc' -delete",
    "cd ~/projects/x && rm -rf *",
    "cd /tmp && rm -rf *",
    "cd \"$DIR\" && rm -rf build",
    "cd ~/projects/x && git commit -m \"it's done\"",
]

# P3: T-05 lokale Gegenstuecke zu den Fern-Sperren
P3_DENY = ["crontab -r", "sudo crontab -u root -r", "chmod -R 777 ~",
           "chown -R nobody /etc", "sudo chmod -R a+w /", "sudo shutdown -h now",
           "systemctl reboot", "ufw disable", "iptables -F"]
P3_ALLOW = ["crontab -l", "crontab -e", "chmod -R u+w ./build", "chmod -R g-w .",
            "chmod -R 700 ~/.ssh", "chown -R marco:marco ~/projects/x",
            "chmod -r datei.txt", "iptables -L -n", "echo shutdown",
            "git commit -m 'reboot-Text: it''s fine'"]


@pytest.mark.parametrize("command", P1_DENY + P2_DENY + P3_DENY)
def test_patches_deny(command):
    code, err = run_hook(command)
    assert code == 2, f"erwartet deny, exit {code}: {command!r}"


@pytest.mark.parametrize("command", P1_ALLOW + P2_ALLOW + P3_ALLOW)
def test_patches_allow(command):
    code, err = run_hook(command)
    assert code == 0, f"erwartet allow, exit {code} ({err}): {command!r}"
