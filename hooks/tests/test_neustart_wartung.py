#!/usr/bin/env python3
"""Tests fuer scripts/neustart_wartung.py (Ruhefenster + Boot-Pruefung, Auto-Reboot 08.12.2026) und das
Neustart-Ruhefenster in zentrale_eingang.melden() sowie den Klassen-Eintrag "Neustart-Pruefung: ".

Laufen isoliert im Temp-Verzeichnis: systemctl, tailscale, rc-notify, routine_md und rc-mail sind Attrappen,
HTTP-Pruefungen gehen an einen lokalen Testserver. Nie gegen ~/.claude/state.
Aufruf: python3 -m unittest ~/.claude/hooks/tests/test_neustart_wartung.py
"""
import http.server
import importlib
import json
import os
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

SCRIPTS = Path.home() / ".claude" / "scripts"
sys.path.insert(0, str(SCRIPTS))

FAKE_SC = r'''#!/usr/bin/env python3
import json, os, sys
cfg = json.load(open(os.environ["FAKE_SC_JSON"]))
a = [x for x in sys.argv[1:] if x != "--user"]
if a[0] == "is-system-running":
    print(cfg.get("system", "running")); sys.exit(0 if cfg.get("system") == "running" else 1)
if a[0] == "is-enabled":
    print(cfg.get("enabled", {}).get(a[1], "enabled")); sys.exit(0)
if a[0] == "is-active":
    s = cfg.get("active", {}).get(a[1], "active"); print(s); sys.exit(0 if s == "active" else 3)
if a[0] == "list-unit-files":
    print("claude-rc-eins.service enabled enabled\nclaude-rc-watchdog.service enabled enabled"); sys.exit(0)
if a[0] == "show":
    print("Tue 2026-12-08 05:31:00 CET"); sys.exit(0)
if a[0] == "list-units":
    sys.exit(0)
sys.exit(0)
'''

FAKE_REC = r'''#!/usr/bin/env bash
# zeichnet Argumente, stdin und den Inhalt der Ruhe-Datei zum Aufrufzeitpunkt auf
{ printf '%s\n' "ARGS: $*"; printf 'RUHE: %s\n' "$(cat "$FAKE_RUHE" 2>/dev/null)"; [ -t 0 ] || cat; echo "---"; } >>"$FAKE_REC_LOG"
exit 0
'''


class _Ok(http.server.BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'{"healthy":true}')

    def log_message(self, *a):
        pass


class Basis(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.t = Path(self.tmp.name)
        self.env_alt = dict(os.environ)
        self.cfg = self.t / "sc.json"
        self.cfg.write_text(json.dumps({"system": "running"}))
        sc = self.t / "systemctl"
        sc.write_text(FAKE_SC)
        sc.chmod(0o755)
        ts = self.t / "tailscale"
        ts.write_text('#!/bin/sh\necho \'{"BackendState":"Running"}\'\n')
        ts.chmod(0o755)
        rec = self.t / "rec.sh"
        rec.write_text(FAKE_REC)
        rec.chmod(0o755)
        self.rec_log = self.t / "rec.log"
        self.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Ok)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{self.srv.server_address[1]}/"
        os.environ.update({
            "NEUSTART_STATE": str(self.t / "state"), "NEUSTART_LOG": str(self.t / "nw.log"),
            "NEUSTART_NOTIFY": str(rec), "NEUSTART_ROUTINE_MD": str(rec), "NEUSTART_SYSTEMCTL": str(sc),
            "NEUSTART_TAILSCALE": str(ts), "NEUSTART_NACHFRIST_S": "0", "NEUSTART_TAKT_S": "0",
            "NEUSTART_MCP_URL": url, "NEUSTART_NTFY_URL": url, "FAKE_SC_JSON": str(self.cfg),
            "FAKE_REC_LOG": str(self.rec_log), "FAKE_RUHE": str(self.t / "state" / "neustart-ruhe.until"),
        })
        os.environ.pop("NEUSTART_JETZT", None)
        import neustart_wartung
        self.N = importlib.reload(neustart_wartung)

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        os.environ.clear()
        os.environ.update(self.env_alt)
        self.tmp.cleanup()

    def sc(self, **kw):
        d = json.loads(self.cfg.read_text())
        d.update(kw)
        self.cfg.write_text(json.dumps(d))

    def wert(self, name):
        p = self.t / "state" / name
        return p.read_text().split()[0] if p.exists() else None


class VorNeustart(Basis):
    def test_laufendes_system_setzt_nichts(self):
        self.assertEqual(self.N.main(["vor-neustart"]), 0)
        self.assertIsNone(self.wert("neustart-ruhe.until"))
        self.assertIsNone(self.wert("neustart-geplant.ts"))

    def test_herunterfahren_setzt_fenster_und_marker(self):
        self.sc(system="stopping")
        os.environ["NEUSTART_JETZT"] = "1000000"
        self.N.main(["vor-neustart"])
        self.assertEqual(self.wert("neustart-ruhe.until"), str(1000000 + 1140))
        self.assertEqual(self.wert("rc-wartung.until"), str(1000000 + 1140))
        self.assertEqual(self.wert("neustart-geplant.ts"), "1000000")

    def test_fenster_unter_watchdog_grenze(self):
        self.assertLessEqual(self.N.FENSTER_S, 1200)

    def test_erzwingen(self):
        self.N.main(["vor-neustart", "--erzwingen"])
        self.assertIsNotNone(self.wert("neustart-ruhe.until"))


class NachBoot(Basis):
    def test_ohne_marker_bleibt_aus(self):
        self.N.main(["nach-boot"])
        self.assertIsNone(self.wert("neustart-ruhe.until"))

    def test_frischer_marker_erneuert(self):
        self.sc(system="stopping")
        os.environ["NEUSTART_JETZT"] = "1000000"
        self.N.main(["vor-neustart"])
        os.environ["NEUSTART_JETZT"] = "1000600"      # Boot 10 min spaeter
        self.N.main(["nach-boot"])
        self.assertEqual(self.wert("neustart-ruhe.until"), str(1000600 + 1140))

    def test_alter_marker_bleibt_aus(self):
        st = self.t / "state"
        st.mkdir()
        (st / "neustart-geplant.ts").write_text("1000000\n")
        os.environ["NEUSTART_JETZT"] = str(1000000 + 3 * 3600)
        self.N.main(["nach-boot"])
        self.assertIsNone(self.wert("neustart-ruhe.until"))


class Pruefen(Basis):
    def test_alles_ok_report_ohne_alarm(self):
        self.assertEqual(self.N.main(["pruefen"]), 0)
        log = self.rec_log.read_text()
        self.assertIn("ARGS: neustart_pruefung OK", log)
        self.assertNotIn("ALARM", log)
        self.assertIn("claude-rc-eins (user): active", log)
        self.assertNotIn("claude-rc-watchdog", log)

    def test_fehler_alarm_nach_fensterende(self):
        self.sc(system="stopping")
        self.N.main(["vor-neustart"])                       # Fenster + Marker wie beim echten Neustart
        self.sc(system="running", active={"recon-bot": "failed"})
        vorher = int(time.time())
        self.assertEqual(self.N.main(["pruefen"]), 1)
        log = self.rec_log.read_text()
        self.assertIn("ARGS: Neustart-Pruefung: 1 Dienste fehlen", log)
        self.assertIn("ALARM", log)
        self.assertIn("recon-bot: failed", log)
        self.assertIn("ARGS: neustart_pruefung FAIL", log)
        self.assertIn("## BRAUCHT", log)
        # Zum Zeitpunkt des Alarms ist das Fenster schon beendet (Wert <= jetzt).
        ruhe_beim_alarm = int(log.split("ARGS: Neustart-Pruefung")[1].split("RUHE: ")[1].split()[0])
        self.assertLessEqual(ruhe_beim_alarm, int(time.time()))
        self.assertGreaterEqual(ruhe_beim_alarm, vorher)
        self.assertEqual(self.wert("neustart-geplant.ts"), "0")

    def test_deaktivierte_unit_wird_nicht_geprueft(self):
        self.sc(enabled={"satisfactory2": "disabled"}, active={"satisfactory2": "inactive"})
        self.assertEqual(self.N.main(["pruefen"]), 0)

    def test_trocken_meldet_nichts(self):
        self.sc(active={"nginx": "failed"})
        self.assertEqual(self.N.main(["pruefen", "--trocken"]), 1)
        self.assertFalse(self.rec_log.exists())


class EingangRuhe(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.t = Path(self.tmp.name)
        self.env_alt = dict(os.environ)
        mail = self.t / "mail.sh"
        mail.write_text('#!/bin/sh\necho "$1" >>"$FAKE_MAIL_LOG"\nexit 0\n')
        mail.chmod(0o755)
        self.mail_log = self.t / "mail.log"
        self.ruhe = self.t / "neustart-ruhe.until"
        os.environ.update({"ZENTRALE_DIR": str(self.t / "z"), "ZENTRALE_ERR": str(self.t / "err.log"),
                           "ZENTRALE_MAIL": str(mail), "ZENTRALE_RUHE": str(self.ruhe),
                           "ZENTRALE_HEALTH_LOG": str(self.t / "health.log"),
                           "ZENTRALE_VOLLTEXT_FLAG": str(self.t / "kein_flag"),
                           "FAKE_MAIL_LOG": str(self.mail_log)})
        os.environ.pop("RC_NOTIFY_PUSH", None)
        os.environ.pop("ZENTRALE_JETZT", None)
        import zentrale_eingang
        self.Z = importlib.reload(zentrale_eingang)

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self.env_alt)
        self.tmp.cleanup()

    def eintraege(self):
        p = self.t / "z" / "eingang.jsonl"
        return [json.loads(z) for z in p.read_text().splitlines() if z.strip()] if p.exists() else []

    def test_ohne_fenster_wird_gepusht(self):
        k, _ = self.Z.melden("FritzBox ueber wg0 nicht erreichbar", "test", "ALARM")
        self.assertEqual(k, "ALARM")
        self.assertTrue(self.mail_log.exists())
        self.assertTrue(self.eintraege()[-1].get("gepusht"))

    def test_im_fenster_nur_eingang(self):
        self.ruhe.write_text(f"{int(time.time()) + 600}\n")
        k, eid = self.Z.melden("FritzBox ueber wg0 nicht erreichbar", "test", "ALARM")
        self.assertEqual(k, "ALARM")
        self.assertIsNotNone(eid)
        self.assertFalse(self.mail_log.exists())
        e = self.eintraege()[-1]
        self.assertEqual(e.get("ruhe"), "neustart")
        self.assertNotIn("gepusht", e)

    def test_fenster_zu_weit_in_zukunft_ungueltig(self):
        self.ruhe.write_text(f"{int(time.time()) + 7200}\n")
        self.Z.melden("FritzBox ueber wg0 nicht erreichbar", "test", "ALARM")
        self.assertTrue(self.mail_log.exists())

    def test_abgelaufenes_fenster(self):
        self.ruhe.write_text(f"{int(time.time()) - 5}\n")
        self.assertFalse(self.Z.neustart_ruhe())

    def test_klasse_neustart_pruefung(self):
        kl = self.Z.klassifizieren("Neustart-Pruefung: 2 Dienste fehlen")
        self.assertEqual(kl["klasse"], "ALARM")
        self.assertEqual(kl["kurz"], "Nach Neustart fehlen Dienste")


if __name__ == "__main__":
    unittest.main()
