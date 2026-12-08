#!/usr/bin/env python3
"""Tests fuer scripts/mb_abgleich.py (MB-Abgleich R1-R5, Sync-Analyse 08.12.2026 (b)) und die Anzeige ueber
zentrale_eingang.mb_kandidaten_zeilen() sowie hooks/agent_inbox._zentrale_eingang.

Laufen isoliert gegen einen synthetischen der Nutzer-Block im Temp-Verzeichnis; R4-Quellen und wz-Treffer werden
uebergeben bzw. abgeschaltet (MB_ABGLEICH_OHNE_QUELLEN, MB_ABGLEICH_OHNE_WZ). Nie gegen MARCO_BLOCK.md.
Aufruf: python3 -m unittest ~/.claude/hooks/tests/test_mb_abgleich.py
"""
import datetime
import importlib
import importlib.util
import os
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path.home() / ".claude" / "scripts"
HOOK = Path.home() / ".claude" / "hooks" / "agent_inbox.py"
sys.path.insert(0, str(SCRIPTS))

KOPF = "| | ID | Projekt | Was | Dauer | Warum | gemeldet |\n|---|---|---|---|---|---|---|\n"
ZEILEN = [
    "| [ ] | MB1 | Setup | Normaler Punkt ohne Bezug | 5 min | nichts | 03.12. 10:00 |",
    "| [ ] | MB2 | MB-Stand: MB1 | der Nutzer 03.12. 11:00: weiter so | x |  | 03.12. 11:01 |",
    "| [ ] | MB3 | Allgemein | Fassung A/B/C waehlen | 2 min | Kraftwerk | 04.12. 09:00 ; der Nutzer 04.12. 09:59: ja, Mischung C |",
    "| [ ] | MB4 | Heimnetz | o2 anrufen | 20 min | Stoerung | 02.12. 09:43 ; Frage an der Nutzer: umgesteckt? ja -> nachziehen, nein -> Report |",
    "| [ ] | MB5 | Privat | Aktion der Nutzer heute bis 18 Uhr: Formular senden | 5 min | Frist | 04.12. 10:25 |",
    "| [ ] | MB6 | Design | Tor-Hook (weich bis 02.12., dann hart) beobachten | 5 min | Tor | 01.12. 04:01 |",
    "| [ ] | MB7 | Gamebots | Instanz Pie64_3 angelegt, offen: Spiel installieren und anmelden | 10 min | CoC | 04.12. 09:43 |",
    "| [x] | MB8 | Gamebots | Bot sah Goldrausch auf Pie64_3 | 1 min | Angebot | 04.12. 10:22 |",
    "| [ ] | MB9 | Gamebots RAM | Gast-RAM von Pie64_1 senken | 2 min | Puffer | 04.12. 09:36 |",
    "| [x] | MB10 | Gamebots | Pie64_1 bootet nicht | 10 min | Neustart | 04.12. 12:10 |",
    "| [ ] | MB11 | Mail | Brief senden | 5 min | Frist | 04.12. 10:00 |",
    "| [ ] | MB12 | Discord | Dashboard umstellen | 2 min | Klick | 04.12. 10:00 |",
    "| [ ] | MB13 | PA | Frage F01 | 1 min | Antwort | 04.12. 10:00 |",
    "| [ ] | MB14 | Trading | Alte Meldung | 1 min | x | 06.12. 10:00 |",
    "| [ ] | MB15 | Planer | Seite Artifact AAAAAAAAAAAAAAAAAAAAAA abnehmen | 2 min | Seite | 04.12. 09:00 |",
    "| [ ] | MB16 | Discord | Regeltext posten. Frist: vor dem ersten Wochenpost Mo 07.12. 08:00 | 5 min | Pflicht | 02.12. 09:17 |",
    "| [ ] | MB17 | Setup | Frist: bis 31.12. erledigen | 5 min | spaeter | 02.12. 09:17 |",
]
JETZT = datetime.datetime(2026, 12, 8, 12, 0)


def ts(tag, h=12):
    return datetime.datetime(2026, 12, tag, h, 0).timestamp()


QUELLEN = [
    (ts(5), "PROGRESS Mail", "- MB11 erledigt (Mail 05.12.), alles gut"),
    (ts(5), "PROGRESS Discord", "MB433 gestrichen, MB12 erledigt der Nutzer selbst."),
    (ts(5), "Nachricht PA", "Bitte Antwort „MB13 ja“ an die Zentrale"),
    (ts(5, 9), "Snapshot Trading", "MB14 erledigt"),   # aelter als die Zeile (06.12.) -> zaehlt nicht
]


class Basis(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.t = Path(self.tmp.name)
        self.block = self.t / "MARCO_BLOCK.md"
        self.block.write_text("# Test\n\n" + KOPF + "\n".join(ZEILEN) + "\n", encoding="utf-8")
        self.env_alt = dict(os.environ)
        os.environ.update({"MB_ABGLEICH_OHNE_WZ": "1", "ZENTRALE_DIR": str(self.t / "z"),
                           "ZENTRALE_ERR": str(self.t / "err.log"), "ZENTRALE_MARCO_BLOCK": str(self.block),
                           "ZENTRALE_VOLLTEXT_FLAG": str(self.t / "kein_flag")})
        import mb_abgleich
        self.A = importlib.reload(mb_abgleich)
        self.A.FLAG_AUS = self.t / "mb_kandidaten.off"

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self.env_alt)
        self.tmp.cleanup()

    def kand(self, **kw):
        return {k["mb"]: k for k in self.A.mb_kandidaten(datei=self.block, t=JETZT, quellen=QUELLEN, **kw)}


class Regeln(Basis):
    def test_treffer_und_fehltreffer(self):
        k = self.kand()
        regeln = {mb: sorted(r["regel"] for r in v["treffer"]) for mb, v in k.items()}
        self.assertEqual(regeln, {"MB2": ["R1"], "MB3": ["R2"], "MB5": ["R3"], "MB7": ["R5"], "MB11": ["R4"],
                                  "MB16": ["R3"]})
        self.assertEqual(k["MB5"]["frage"], "erledigt?")
        self.assertEqual(k["MB2"]["frage"], "abhaken?")
        self.assertIn("04.12. 18:00", k["MB5"]["treffer"][0]["quelle"])
        self.assertIn("MB8", k["MB7"]["treffer"][0]["quelle"])

    def test_reihenfolge_staerkste_regel_zuerst(self):
        ks = self.A.mb_kandidaten(datei=self.block, t=JETZT, quellen=QUELLEN)
        self.assertEqual([k["mb"] for k in ks], ["MB2", "MB11", "MB3", "MB7", "MB5", "MB16"])

    def test_flag_aus(self):
        self.A.FLAG_AUS.write_text("", encoding="utf-8")
        self.assertEqual(self.A.mb_kandidaten(datei=self.block, t=JETZT, quellen=QUELLEN), [])

    def test_fehler_bricht_nichts(self):
        self.assertEqual(self.A.mb_kandidaten(datei=self.t, t=JETZT, quellen=QUELLEN), [])   # Verzeichnis statt Datei
        alt = self.A.regel_r2
        self.A.regel_r2 = lambda z: 1 / 0
        try:
            k = self.kand()
        finally:
            self.A.regel_r2 = alt
        self.assertIn("MB2", k)
        self.assertNotIn("MB3", k)

    def test_mb_meldungen(self):
        m = self.A.mb_meldungen
        self.assertEqual(m("MB442/MB440 erledigt")[0][0], [442, 440])
        self.assertEqual(m("MB497/501 (Lyra, plan-ceo-review) waren schon 05:25 erledigt")[0][0], [497, 501])
        self.assertEqual(m("MB459 ja"), [(([459]), "MB459 ja")])
        for neg in ("MB356 [D] umgesetzt (PA 9244a3e), AOS-PA-07 gestrichen", "MB459 erledigt?",
                    "MB442 und MB463 erledigt der Nutzer selbst", "Antwort „MB352 ja“", "MB24 Teil 1 erledigt",
                    "MB460 b 18.12., c automatisch (Setup PC). Geschlossen zusaetzlich", "MB5 noch nicht erledigt",
                    "MB337/MB455 entschieden, nur Folgeschritt offen", "MB12 erledigt bis auf den Push"):
            self.assertEqual(m(neg), [], neg)

    def test_r5_wz(self):
        z = [y for y in self.A.zeilen_lesen(self.block.read_text(encoding="utf-8"), JETZT) if y["mb"] == "MB15"][0]
        eintrag = {"id": "persoenlich/kraftwerk-fassung-02af", "verified": "2026-12-04",
                   "title": "Kraftwerk Fassung 5 liegt als Artifact AAAAAAAAAAAAAAAAAAAAAA", "zeilen": []}
        r = self.A.regel_r5(z, [], {"AAAAAAAAAAAAAAAAAAAAAA": [eintrag]})
        self.assertEqual(r["regel"], "R5")
        self.assertIn("02af", r["quelle"])
        alt = dict(eintrag, verified="2026-12-01")
        self.assertIsNone(self.A.regel_r5(z, [], {"AAAAAAAAAAAAAAAAAAAAAA": [alt]}))


class Anzeige(Basis):
    def setUp(self):
        super().setUp()
        os.environ["MB_ABGLEICH_OHNE_QUELLEN"] = "1"
        os.environ["MB_ABGLEICH_JETZT"] = JETZT.isoformat()
        import zentrale_eingang
        self.Z = importlib.reload(zentrale_eingang)
        # mb_kandidaten_zeilen importiert mb_abgleich selbst; dort dasselbe Flag-Ziel setzen
        sys.modules["mb_abgleich"].FLAG_AUS = self.t / "mb_kandidaten.off"

    def test_hoechstens_fuenf_und_ohne_freitext(self):
        z = self.Z.mb_kandidaten_zeilen(vt=False)
        self.assertTrue(z[0].startswith("MB-Kandidaten"))
        posten = [x for x in z[1:] if x.startswith("- MB")]
        self.assertLessEqual(len(posten), 5)
        self.assertFalse(any("„" in x for x in posten), posten)     # ohne Volltext-Flag keine Belege im Push

    def test_intern_mit_beleg_und_digest(self):
        z = self.Z.mb_kandidaten_zeilen(intern=True)
        self.assertTrue(any("„" in x for x in z[1:]))
        titel, text = self.Z.digest_text(None)
        self.assertIn("MB-Kandidaten", text)

    def test_flag_aus_keine_zeilen(self):
        (self.t / "mb_kandidaten.off").write_text("", encoding="utf-8")
        self.assertEqual(self.Z.mb_kandidaten_zeilen(), [])
        self.assertNotIn("MB-Kandidaten", self.Z.digest_text(None)[1])

    def test_hook_zentrale_hinweis(self):
        spec = importlib.util.spec_from_file_location("agent_inbox_test", HOOK)
        h = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(h)
        h.ZENTRALE_HINWEIS = self.t / "inbox_hinweis.json"
        sys.modules["zentrale_eingang"] = self.Z
        out = h._zentrale_eingang({"cwd": str(h.ZENTRALE_CWD)})
        self.assertIn("MB-Kandidaten", out)
        self.assertIn("mb_eintrag.py --erledigt", out)
        self.assertEqual(h._zentrale_eingang({"cwd": str(h.ZENTRALE_CWD)}), "")   # 30-min-Sperre


if __name__ == "__main__":
    unittest.main()
