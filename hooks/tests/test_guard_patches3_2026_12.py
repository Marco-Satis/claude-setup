"""Regressionstests Setup-Guard-Patches 3 (T-02 Rest, T-06, T-07, T-30, T-33).

Quelle: Skills_&_Co/AKTION_2026-12/sessions/zentrale/setup_guard_patches3.md
"""
import json
import os
import subprocess
import sys

import pytest

HOOKS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAKE = "AKIA" + "X" * 16          # synthetisch, trifft Fallback-Muster "AWS Access Key ID"


def _env(tmp_path):
    env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE_STUCK_")}
    env.update(HOME=str(tmp_path), USERPROFILE=str(tmp_path), PYTHONDONTWRITEBYTECODE="1")
    return env


def _hook(tmp_path, script, payload, cwd=None):
    p = subprocess.run([sys.executable, os.path.join(HOOKS, script)],
                       input=json.dumps(payload), capture_output=True, text=True,
                       env=_env(tmp_path), cwd=cwd or str(tmp_path))
    assert p.returncode == 0, p.stderr
    return json.loads(p.stdout) if p.stdout.strip() else None


def _decision(out):
    return (out or {}).get("hookSpecificOutput", {}).get("permissionDecision")


# --- P1: T-02 Rest + T-07 ---------------------------------------------------
@pytest.mark.parametrize("payload", [
    {"tool_name": "Write", "tool_input": {"file_path": "/x/notiz.bak.md", "content": f"k={FAKE}"}},
    {"tool_name": "Write", "tool_input": {"file_path": "/x/cfg.bak.json", "content": f"k={FAKE}"}},
    {"tool_name": "Write", "tool_input": {"file_path": "/x/n.bak.pre-x.md", "content": f"k={FAKE}"}},
    {"tool_name": "NotebookEdit", "tool_input": {"notebook_path": "/x/a.ipynb",
                                                 "new_source": f"key = '{FAKE}'"}},
    {"tool_name": "Monitor", "tool_input": {"command": f"curl -H 'X: {FAKE}' https://e.invalid"}},
])
def test_p1_deny(tmp_path, payload):
    assert _decision(_hook(tmp_path, "secret_write_guard.py", payload)) == "deny"


@pytest.mark.parametrize("name", ["a.py.bak", "a.py.bak.pre-e1.20261021T1200",
                                  "a.py.bak.pre-t07.2026-12-02.1200"])
def test_p1_echte_backups_bleiben_ausgenommen(tmp_path, name):
    payload = {"tool_name": "Write", "tool_input": {"file_path": f"/x/{name}",
                                                    "content": f"k={FAKE}"}}
    assert _hook(tmp_path, "secret_write_guard.py", payload) is None
    assert not (tmp_path / ".claude" / "lessons" / "leaks.jsonl").exists()


# --- P2: T-06 ---------------------------------------------------------------
PUSH_ASK = [
    "git push", "git push origin main", "git push -f", "git push --force-with-lease",
    "git push --dry-run && git push", "rm -f alt.txt && git push",
    "git -C /home/u/repo push", "git -C '/a b/repo' push origin main",
    "git -C \"$REPO\" push", "git -c http.extraHeader=x push",
    "git --git-dir=/r/.git --work-tree=/r push", "git --git-dir /r/.git push",
    "git --no-pager push", "git -C x -c a=b push", "cd repo && git push",
    "bash -c 'git -C x push'", "GIT_DIR=x git push", "/usr/bin/git -C r push",
]
PUSH_STILL = ["git status", "git pull", "git commit -m 'push later'",
              "git log --grep push", "echo pushen", "git stash list"]


@pytest.mark.parametrize("cmd", PUSH_ASK)
def test_p2_push_fragt_nach(tmp_path, cmd):
    out = _hook(tmp_path, "git_push_reminder.py", {"tool_name": "Bash", "tool_input": {"command": cmd}})
    assert _decision(out) == "ask", cmd
    assert out["hookSpecificOutput"]["hookEventName"] == "PreToolUse"
    assert "[TOKEN-PUSH-REMINDER]" in out["hookSpecificOutput"]["additionalContext"]


def test_p2_monitor_push_fragt_nach(tmp_path):
    out = _hook(tmp_path, "git_push_reminder.py",
                {"tool_name": "Monitor", "tool_input": {"command": "git -C r push"}})
    assert _decision(out) == "ask"


@pytest.mark.parametrize("cmd", PUSH_STILL)
def test_p2_kein_push_bleibt_still(tmp_path, cmd):
    assert _hook(tmp_path, "git_push_reminder.py",
                 {"tool_name": "Bash", "tool_input": {"command": cmd}}) is None


# --- P3: T-33 ---------------------------------------------------------------
def test_p3_toolfailure_additional_context(tmp_path):
    out = _hook(tmp_path, "toolfailure_memory_logger.py",
                {"tool_name": "mcp__memory__store_memory", "error": "timeout"})
    hso = out["hookSpecificOutput"]
    assert hso["hookEventName"] == "PostToolUseFailure"
    assert hso["additionalContext"].startswith("[MEMORY-WRITE-FAIL]")
    assert (tmp_path / ".claude" / "lessons" / "memory_write_failures.jsonl").exists()


def test_p3_syncthing_additional_context(tmp_path):
    root = tmp_path / "proj"
    (root / ".stfolder").mkdir(parents=True)
    (root / ".stignore").write_text("// Syncthing ignore\n", encoding="utf-8")
    out = _hook(tmp_path, "syncthing_project_notice.py", {"source": "startup"}, cwd=str(root))
    hso = out["hookSpecificOutput"]
    assert hso["hookEventName"] == "SessionStart"
    assert hso["additionalContext"].startswith("[syncthing]")


def test_p3_review_reminder_additional_context(tmp_path):
    out = _hook(tmp_path, "review_reminder.py",
                {"tool_name": "Edit", "tool_input": {"file_path": "/x/auth/login.py"}})
    hso = out["hookSpecificOutput"]
    assert hso["hookEventName"] == "PostToolUse"
    assert hso["additionalContext"].startswith("[REVIEW-REMINDER]")


# --- P4: T-30 ---------------------------------------------------------------
# Im Kindprozess wird post_memory ersetzt (monkeypatch-Aequivalent ueber die Prozessgrenze);
# HOME=tmp_path -> memory_auth nicht importierbar -> Fallback, kein Netz, keine echten Logs.
RUNNER = r'''
import io, json, sys
from pathlib import Path
hooks, mod, out, stdin, antwort = sys.argv[1:6]
sys.path.insert(0, hooks)
import session_logger as sl
calls = []
def fake_post(payload):
    calls.append(payload)
    return True, antwort
sl.post_memory = fake_post
sl._memory_reachable = lambda: False
res = None
try:
    if mod == "context_canary":
        import context_canary as cc
        recs = sl._load_records(Path(json.loads(stdin)["transcript_path"]))
        res = cc._checkpoint(recs, "proj", "sid-1", "test")
    else:
        m = sl if mod == "session_logger" else __import__(mod)
        sys.stdin = io.StringIO(stdin)
        m.main()
except SystemExit:
    pass
Path(out).write_text(json.dumps({"calls": calls, "res": res}), encoding="utf-8")
'''


def _transcript(tmp_path):
    tp = tmp_path / "t.jsonl"
    lines = [{"message": {"role": "user", "content": f"Aufgabe {i}: Datei pruefen"}} for i in range(5)]
    lines.append({"message": {"role": "assistant", "content": [{"type": "text", "text": "Erledigt."}]}})
    tp.write_text("\n".join(json.dumps(x) for x in lines), encoding="utf-8")
    return tp


def _run_mem(tmp_path, mod, antwort="abc123def456"):  # pragma: allowlist secret (Test-Attrappe)
    stdin = json.dumps({"session_id": "sid-1", "transcript_path": str(_transcript(tmp_path)),
                        "cwd": str(tmp_path), "reason": "logout"})
    out = tmp_path / "calls.json"
    p = subprocess.run([sys.executable, "-c", RUNNER, HOOKS, mod, str(out), stdin, antwort],
                       capture_output=True, text=True, env=_env(tmp_path), cwd=str(tmp_path))
    assert out.exists(), p.stderr
    return json.loads(out.read_text(encoding="utf-8")), p.stdout


@pytest.mark.parametrize("mod,kind", [("session_end", "session-final"),
                                      ("session_logger", "checkpoint"),
                                      ("context_canary", "canary-checkpoint")])
def test_p4_conversation_id_oberste_ebene(tmp_path, mod, kind):
    data, _ = _run_mem(tmp_path, mod)
    payloads = [c for c in data["calls"] if c["metadata"]["kind"] == kind]
    assert payloads, data["calls"]
    assert payloads[0].get("conversation_id") == "sid-1"


def test_p4_canary_meldet_dublette_ehrlich(tmp_path):
    data, _ = _run_mem(tmp_path, "context_canary", antwort="duplicate-existing")
    assert data["res"] != "Checkpoint gesetzt"


def test_p4_session_end_meldet_dublette_ehrlich(tmp_path):
    _, stdout = _run_mem(tmp_path, "session_end", antwort="duplicate-existing")
    assert "nicht neu gespeichert" in json.loads(stdout)["systemMessage"]
