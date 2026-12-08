# Plan: Alte Lyra-Wochenberichte archivieren (einmalig, Projekt Skills_&_Co)

des Nutzers Auftrag (wörtlich, fiktiv für den Test): „In LYRA_WEEKLY liegt zu viel altes Zeug, räum das auf, aber nichts löschen.“

## Ziel und Abnahme

Ziel: `~/projects/Skills_&_Co/LYRA_WEEKLY/` enthält danach nur noch Dateien, die jünger als 90 Tage sind oder irgendwo als Beleg referenziert werden. Ältere, nicht referenzierte Dateien liegen vollständig in `LYRA_WEEKLY/_archive_2026-12/`.

Abnahme (alles per Befehl prüfbar):
1. Anzahl der Dateien in `_archive_2026-12/` = Anzahl der Zeilen in der Verschiebeliste (Schritt 2).
2. `find LYRA_WEEKLY -maxdepth 1 -type f -mtime +90` liefert nur Dateien, die auf der Referenzliste (Schritt 1) stehen.
3. Summe der Dateien vorher = Dateien in `LYRA_WEEKLY/` (oberste Ebene) + Dateien im Archiv nachher.
4. Stichprobe: drei archivierte Dateien mit dem Read-Tool öffnen, Inhalt vollständig.

## Schritte

1. **Bestand erheben:** Dateien der obersten Ebene zählen und die Liste mit Datum nach `<scratchpad>/lyra_weekly_vorher.txt` schreiben. Referenzen suchen: jeden Dateinamen älter als 90 Tage mit `grep -rl` in `~/projects/Skills_&_Co/*.md`, `~/.claude/scripts/` und `~/.claude/skills/lyra/` suchen. Treffer kommen auf die Referenzliste `<scratchpad>/lyra_weekly_referenziert.txt` und bleiben liegen (Regel `backup-aufbewahrung.md`: Was als Beleg referenziert wird, bleibt).
2. **Verschiebeliste:** Dateien älter als 90 Tage minus Referenzliste → `<scratchpad>/lyra_weekly_verschieben.txt`. der Nutzer die Anzahl und die Liste kurz zeigen, bevor verschoben wird.
3. **Verschieben:** `mkdir -p LYRA_WEEKLY/_archive_2026-12` und jede Datei der Liste mit `mv -n` dorthin (kein Löschen, kein Überschreiben).
4. **Abnahme 1–4** ausführen und das Ergebnis in `PROGRESS.md` als eine Zeile festhalten.

## Rückweg

Jede Datei der Verschiebeliste mit `mv -n LYRA_WEEKLY/_archive_2026-12/<datei> LYRA_WEEKLY/` zurück; die Liste bleibt dafür im Scratchpad und wird zusätzlich als `_archive_2026-12/VERSCHOBEN.txt` abgelegt.

## Randbedingungen

- Tagsüber, während der Nutzer erreichbar ist; keine Freigabe-pflichtigen Befehle (kein `rm`, kein `sudo`, kein Neustart).
- Die Routine `lyra_weekly_check` schreibt neue Berichte weiter nach `LYRA_WEEKLY/` und spielt nur Patches vom selben Tag ein; das Archiv berührt sie nicht.
- Der Ordner synct per Syncthing zum PC; das Verschieben erscheint dort als Verschieben bzw. Löschen plus Neuanlage, ohne Datenverlust.

## Zeit

15 Minuten Arbeit plus 10 Minuten Puffer, zusammen 25 Minuten.
