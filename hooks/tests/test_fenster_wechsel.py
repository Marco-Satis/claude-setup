"""Fensterwechsel 800K -> 400K (03.12.2026): alte Sessions rechnen mit dem alten Fenster."""
import importlib.util
import json
import os

import pytest

HOOK = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "context_threshold_warning.py")


def _modul(tmp_path, wert):
    spec = importlib.util.spec_from_file_location("ctw_test", HOOK)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    s = tmp_path / "settings.json"
    s.write_text(json.dumps({"autoCompactWindow": wert}), encoding="utf-8")
    m.SETTINGS_PATH = s
    m._SESSION_FENSTER = None
    return m


def _transkript(tmp_path, ts):
    t = tmp_path / "t.jsonl"
    t.write_text(json.dumps({"type": "summary"}) + "\n" + json.dumps({"timestamp": ts, "type": "user"}) + "\n",
                 encoding="utf-8")
    return t


@pytest.mark.parametrize("ts,erwartet", [
    ("2026-12-03T21:50:00.000Z", 800_000),   # vor dem Wechsel gestartet
    ("2026-12-03T21:56:00.000Z", 400_000),   # danach gestartet
])
def test_fenster_nach_startzeit(tmp_path, monkeypatch, ts, erwartet):
    monkeypatch.delenv("CLAUDE_CODE_AUTO_COMPACT_WINDOW", raising=False)
    monkeypatch.delenv("DISABLE_AUTO_COMPACT", raising=False)
    m = _modul(tmp_path, 400000)
    assert m.auto_compact_fenster(_transkript(tmp_path, ts)) == erwartet


def test_ohne_zeitstempel_gilt_settings(tmp_path, monkeypatch):
    monkeypatch.delenv("CLAUDE_CODE_AUTO_COMPACT_WINDOW", raising=False)
    m = _modul(tmp_path, 400000)
    t = tmp_path / "leer.jsonl"
    t.write_text("{}\n", encoding="utf-8")
    assert m.auto_compact_fenster(t) == 400_000


def test_anderer_wert_bleibt_unberuehrt(tmp_path, monkeypatch):
    monkeypatch.delenv("CLAUDE_CODE_AUTO_COMPACT_WINDOW", raising=False)
    m = _modul(tmp_path, 600000)
    assert m.auto_compact_fenster(_transkript(tmp_path, "2026-12-01T10:00:00Z")) == 600_000
