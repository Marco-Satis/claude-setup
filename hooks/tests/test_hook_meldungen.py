"""Hook-Meldungen erreichen das Modell (S01, S02) bzw. werden ausgewertet (S06).

Quelle: Skills_&_Co/AKTION_2026-12/sessions/zentrale/setup_guard_patches2.md
"""
import json
import os
import subprocess
import sys

HOOKS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(os.path.dirname(HOOKS), "scripts")


def _env(tmp_path):
    env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE_STUCK_")}
    env.update(HOME=str(tmp_path), USERPROFILE=str(tmp_path), PYTHONDONTWRITEBYTECODE="1")
    return env


def test_s01_stuck_detector_additional_context(tmp_path):
    payload = json.dumps({"tool_name": "Bash", "session_id": "t1",
                          "error": "connection refused on port 8000"})
    out = ""
    for _ in range(3):                       # THRESHOLD-Default 3
        out = subprocess.run([sys.executable, os.path.join(HOOKS, "stuck_detector.py")],
                             input=payload, capture_output=True, text=True,
                             env=_env(tmp_path)).stdout
    hso = json.loads(out)["hookSpecificOutput"]
    assert hso["hookEventName"] == "PostToolUseFailure"
    assert hso["additionalContext"].startswith("[FESTGEFAHREN]")


def test_s02_secret_leak_additional_context(tmp_path):
    fake = "AKIA" + "X" * 16                 # synthetisch, kein echter Schluessel
    out = subprocess.run([sys.executable, os.path.join(HOOKS, "secret_leak_detector.py")],
                         input=json.dumps({"prompt": f"bitte pruefen: {fake} danke"}),
                         capture_output=True, text=True, env=_env(tmp_path)).stdout
    hso = json.loads(out)["hookSpecificOutput"]
    assert hso["hookEventName"] == "UserPromptSubmit"
    assert "[SECRET-LEAK-DETECTED]" in hso["additionalContext"]
    assert fake not in out


def test_s06_agent_integrity_hook_drift_exit0(tmp_path):
    script = os.path.join(SCRIPTS, "agent_integrity.py")
    (tmp_path / "a.md").write_text("eins", encoding="utf-8")
    subprocess.run([sys.executable, script, "generate", "--dir", str(tmp_path)],
                   check=True, capture_output=True)
    (tmp_path / "a.md").write_text("zwei", encoding="utf-8")
    p = subprocess.run([sys.executable, script, "verify", "--hook", "--dir", str(tmp_path)],
                       capture_output=True, text=True)
    assert p.returncode == 0
    assert "CHANGED: a.md" in json.loads(p.stdout)["systemMessage"]
    p2 = subprocess.run([sys.executable, script, "verify", "--dir", str(tmp_path)],
                        capture_output=True, text=True)
    assert p2.returncode == 1
