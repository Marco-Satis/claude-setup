# Office-Dokumente vor der Übergabe selbst ansehen (Global Rule)

> Erarbeitet 2026-08-25 in der NTE-Session (PC), auf netcup verifiziert am selben Tag.

## Kernregel

**Wer ein Office-Dokument baut, prüft es vor der Übergabe optisch selbst.** Nicht die
XML-Struktur zählen, sondern die gerenderte Seite ansehen.

Das ist kein Stil-Anspruch, sondern deckt eine Fehlerklasse ab, die strukturell unsichtbar
ist. Beim ersten selbst gerenderten Blick fielen sofort drei Layoutfehler auf, die jede
XML-Prüfung passiert hätten: zwei umbrechende Tabellenköpfe („Slots" wurde zu „Slot/s",
„Rang" zu „Ran/g") und eine Fußzeile mit gemischten Schriftgrößen. Tabellen zählen und
Felder kontrollieren beantwortet die Frage „ist es drin", nie die Frage „sitzt es".

## Der Weg

Ein Aufruf, auf beiden Maschinen identisch:

```bash
python ~/.claude/scripts/docx_render.py bericht.docx
```

Das Skript konvertiert per LibreOffice nach PDF, rendert die Seiten mit `pymupdf` als PNG
und gibt die Pfade aus. **Danach die PNGs mit dem Read-Tool ansehen** — erst dann ist die
Prüfung erfolgt.

Nützliche Schalter:

| Schalter | Zweck |
|---|---|
| `--pages 1,3` | nur bestimmte Seiten (spart Zeit bei langen Dokumenten) |
| `--dpi 150` | höhere Auflösung für Detailfragen |
| `--clip 0,0.85,1,1` | Ausschnitt als Anteile `x0,y0,x1,y1` — hier: nur die Fußzeile, groß |

Der Ausschnitt ist der Weg, um einen einzelnen Tabellenkopf oder eine Fußzeile genau zu
prüfen, statt eine 110-dpi-Vollseite zu deuten.

## Voraussetzungen und Fallstricke

Versionen und Nachinstallieren je Maschine: wz `setup/docx-render-py-rendert-office-dokumente-zu-png-19cc`. Die Windows-,
Profil-Lock- und Poppler-Fallen löst `docx_render.py` selbst (wz `setup/office-tooling-fallstricke-windows-braucht-soffice-e12a`).
Offen bleiben zwei:
- **Das `docx`-npm-Paket ist NICHT vorinstalliert**, obwohl die Skill-Doku es behauptet: `npm install docx`.
- **HTML → DOCX braucht einen expliziten Filternamen** (`--convert-to 'docx:MS Word 2007 XML'`), sonst schlägt die
  Konvertierung still fehl.

## Zwei Erkenntnisse für docx-js

- **Seitenzahl-Feldwerte erben die Schriftgröße vom `TextRun` nicht.**
  `new TextRun({ children: [PageNumber.CURRENT], size: 17 })` ergibt gemischte Größen.
  Lösung: eigene `paragraphStyles`-Formatvorlage mit `run: { size }` anlegen und den Absatz
  per `style:` daran hängen.
- **Schmale Tabellenspalten brauchen kleinere Zellränder**, sonst brechen kurze Köpfe wie
  „Rang" um. Bewährt: `< 800 DXA → 60`, `< 1100 → 90`, sonst `130`.
