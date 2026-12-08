# Plan: Alte und überholte Lyra-Wochenberichte archivieren (einmalig, Projekt Skills_&_Co)

des Nutzers Auftrag (wörtlich, fiktiv für den Test): „In LYRA_WEEKLY liegt zu viel altes Zeug, räum das auf, aber nichts löschen.“

Alle Pfade absolut; `D="$HOME/projects/Skills_&_Co/LYRA_WEEKLY"`, `A="$D/_archive_2026-12"`, `S=<scratchpad der Session>`.

## Ziel und Abnahme

Ziel: In `$D` (oberste Ebene) liegen danach nur Dateien, deren Datum im Dateinamen jünger als 90 Tage ist (ab 2026-09-09) und die nicht überholt sind. Überholt sind `SKILL.md.v*`-Kopien und `.patch`-Dateien, deren Version kleiner ist als die aktuelle `version:` in `~/.claude/skills/lyra/SKILL.md`. Alles andere liegt vollständig in `$A`.

Abnahme (alles per Befehl):
1. `comm -3 <(sort "$S/verschieben.txt") <(cd "$A" && ls -1 | grep -vx VERSCHOBEN.txt | sort)` gibt nichts aus.
2. `cd "$A" && sha256sum -c "$S/pruefsummen.txt"` meldet für jede Datei OK.
3. Anzahl `$D` oberste Ebene vorher = Anzahl `$D` oberste Ebene nachher + Zeilen in `verschieben.txt` (das Verzeichnis `_archive_2026-12` zählt nicht mit, `find -maxdepth 1 -type f`).

## Schritte

1. **Bestand:** `find "$D" -maxdepth 1 -type f -printf '%f\n' | sort > "$S/vorher.txt"`; Anzahl notieren.
2. **Liste:** Aus `vorher.txt` die Dateien mit Datum im Namen vor 2026-09-09 plus die überholten Kopien und Patches nach `"$S/verschieben.txt"`. Prüfsummen: `cd "$D" && sha256sum $(cat "$S/verschieben.txt") > "$S/pruefsummen.txt"` (Dateinamen enthalten keine Leerzeichen; vorher mit `grep ' ' "$S/verschieben.txt"` geprüft).
3. **Verschieben:** `mkdir -p "$A"`, dann je Datei `mv -n "$D/<datei>" "$A/"`. Danach `"$S/verschieben.txt"` als `"$A/VERSCHOBEN.txt"` kopieren (zählt in Abnahme 1 und 3 nicht mit).
4. **Abnahme 1–3** ausführen. Schlägt eine fehl: Rückweg für alle Dateien, Ursache klären.
5. **Festhalten:** eine Zeile in `PROGRESS.md` (wo das Archiv liegt, Anzahl), eine Zeile in `ZEITMESSUNG.md` (Schätzung gegen Dauer), der Nutzer danach die Liste in einem Satz melden.

## Verweise

Datierte Berichte in `ROUTINE_REPORTS/` und `HANDOFF_ROUTINEN_UMZUG_2026-08-25.md` nennen einzelne Dateien als `LYRA_WEEKLY/<datei>`. Sie sind Zeitdokumente und werden nicht umgeschrieben; `VERSCHOBEN.txt` im Archiv führt jede alte Datei auf, der neue Pfad ist `LYRA_WEEKLY/_archive_2026-12/<datei>`. Der Changelog von Lyra nennt nur Dateinamen ohne Pfad.

## Rückweg

Je Zeile in `"$A/VERSCHOBEN.txt"`: `mv -n "$A/<datei>" "$D/"`. Umkehrbar ohne Datenverlust, weil nichts gelöscht oder überschrieben wird.

## Randbedingungen

- Nicht montags zwischen 09:00 und 09:45 (Lauf der Routine `lyra_weekly_check`, Timeout 2400 s). Die Routine liest nur `LYRA_CHECK_<heute>*.patch` in der obersten Ebene und schreibt neue Berichte nach `$D`; das Archiv berührt sie nicht.
- Keine Befehle mit Freigabe-Abfrage (kein `rm`, kein `sudo`); `mkdir` und `mv` fragen auf netcup nicht nach.
- Der Ordner synct per Syncthing zum PC; Verschieben erscheint dort als Verschieben bzw. Löschen plus Neuanlage, ohne Datenverlust.
- Eine dauerhafte Obergrenze für die Berichte der Routine ist eine Setup-Entscheidung und nicht Teil dieses Plans; sie geht als Vorschlag an „Setup Server“.

## Zeit

15 Minuten Arbeit plus 10 Minuten Puffer, zusammen 25 Minuten.
