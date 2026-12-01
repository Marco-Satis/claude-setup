# Office-Dokumente vor der Übergabe selbst ansehen (Global Rule)

> Erarbeitet 2026-08-25 (NTE-Session, auf netcup verifiziert): Der erste gerenderte Blick zeigte drei Layoutfehler, die
> jede XML-Prüfung passiert hätten (umbrechende Tabellenköpfe „Slot/s“ und „Ran/g“, Fußzeile mit gemischten Schriftgrößen).

## Kernregel

**Wer ein Office-Dokument (`.docx`, `.odt`, `.pptx`, `.xlsx`) baut oder umbaut, prüft es vor der Übergabe optisch
selbst.** Tabellen zählen und Felder kontrollieren beantwortet „ist es drin“, nie „sitzt es“.

```bash
python ~/.claude/scripts/docx_render.py bericht.docx    # beide Maschinen; Schalter --pages, --dpi, --clip: --help
```

Das Skript rendert über LibreOffice und `pymupdf` PNG-Seiten und gibt die Pfade aus. **Danach die PNGs mit dem
Read-Tool ansehen** — erst dann ist die Prüfung erfolgt. Einen Tabellenkopf oder eine Fußzeile als Ausschnitt groß
rendern (`--clip 0,0.85,1,1` = nur die Fußzeile), statt eine 110-dpi-Vollseite zu deuten.

## Voraussetzungen und Fallstricke

Versionen und Nachinstallieren je Maschine: wz `setup/docx-render-py-rendert-office-dokumente-zu-png-19cc`. Die Windows-,
Profil-Lock- und Poppler-Fallen löst `docx_render.py` selbst (wz `setup/office-tooling-fallstricke-windows-braucht-soffice-e12a`).
Offen bleiben zwei:
- **Das `docx`-npm-Paket ist NICHT vorinstalliert**, obwohl die Skill-Doku es behauptet: `npm install docx`.
- **HTML → DOCX braucht einen expliziten Filternamen** (`--convert-to 'docx:MS Word 2007 XML'`), sonst schlägt die
  Konvertierung still fehl.

## docx-js

- **Seitenzahl-Feldwerte erben die Schriftgröße vom `TextRun` nicht** (`new TextRun({ children: [PageNumber.CURRENT],
  size: 17 })` ergibt gemischte Größen): eigene `paragraphStyles`-Formatvorlage mit `run: { size }` anlegen und den
  Absatz per `style:` daran hängen.
- **Schmale Tabellenspalten brauchen kleinere Zellränder**, sonst brechen kurze Köpfe wie „Rang“ um. Bewährt:
  `< 800 DXA → 60`, `< 1100 → 90`, sonst `130`.
