# Sichtbare Ergebnisse: Profi-Niveau als Mindestmaß (Global Rule)

> der Nutzer 2026-11-13, bestätigt (wz `setup/mindestmass-sichtbarer-ergebnisse-erfahrene-4bef`): Erfahrene Designer und
> Entwickler dürfen auf den ersten Blick nicht erkennen, dass KI beteiligt war. Das ist das Mindestmaß.

## Kernregel

1. **Nichts Sichtbares ungesehen übergeben.** Oberflächen, Seiten, Dashboards, Grafiken und Animationen vor der Übergabe
   rendern und mit dem Read-Tool ansehen: 390 und 1280 px, bei Animationen mehrere Zeitpunkte, nie
   `--virtual-time-budget`; Echtzeit für Ruckeln, Schrittbilder für die Kurve. Werkzeug `visual_sheet.mjs --pruefen`, läuft
   auf netcup und am PC (am PC seit 01.12.2026, Chrome mit Rückfall auf msedge; genauen Aufruf nennt `design_tor.py`),
   Bewegung nach `~/.claude/scripts/visual_sheet_checkliste.md`. Office-Dateien: [docx-visual-check](docx-visual-check.md).
2. **Gegen KI-Merkmale prüfen**, nicht nur „sieht ordentlich aus“: Anti-KI-Checkliste `~/.claude/templates/anti_ki_checkliste.md`
   (ein harter oder drei weiche Befunde = durchgefallen). `design-taste-frontend` ist nachrangig, Barrierefreiheit
   (WCAG 2.2) geht vor. **Tor:** Befund → verbessern, neu rendern, erneut ansehen, höchstens 3 Runden; ein Restbefund
   steht im Übergabesatz. Das Tor gilt auch für Artifacts und geht dem „check once“ und den Standardschriften (Inter,
   Space Grotesk) aus `artifact-design` vor.
   **Stufen** (Pflichtteile im Gerüst `pruefung.md`): K Text-, Farb-, Abstandsfix (A1–A15); L Komponente, Animation (dazu
   M1–M12 und Zweitblick Claude); V ganze Seite, Dashboard, neues Artifact (dazu Vorbild, Zwei-Durchgänge-Plan, Zweitblick
   Claude und Codex). Zweitblick nach `~/.claude/templates/design_zweitblick.md`.
3. **Von echten Vorbildern ausgehen:** fremde Seiten mit `site-anatomy` zerlegen, Technik mit `leanrea`, dann im eigenen
   Design umsetzen (keine Marken- oder Logoübernahme). Bei Stufe V ist ein Vorbild Standard, ohne nur auf des Nutzers
   ausdrückliches „ohne Vorbild“. **Vor jedem Design (L und V) `~/.claude/templates/profi_kanon.md` lesen** und das
   Vorbild aus `~/.claude/skills/site-anatomy/references/vorbilder.md` wählen. **Im Tor:** Entwurf und Vorbild in 1280 und
   390 px nebeneinander rendern und ansehen, Abweichungen in Zahlen nach V1–V20 des Kanons (Abschnitt 7) ins Prüfprotokoll.
4. **Bewegung:** Kein Überschwingen oder Federn (Anti-KI A12, hart). Dauerbewegung nur als ein benannter
   Signaturmoment, über 5 s mit Pause- oder Stopp-Möglichkeit (WCAG 2.2.2) und immer mit Reduced-Motion-Variante;
   dafür gehen WCAG und `impeccable` vor `design-taste-frontend` (MB84; von der Nutzer am 14.11. bestätigt, MB133).
5. Erst danach der Nutzer zeigen, mit einem Satz, was geprüft wurde.
6. **Zielgruppe entscheidet (der Nutzer 06.12.2026 02:05, MB496):** Arbeitsdateien nur für der Nutzer (Baupläne, Rechnungen,
   Konzepte, Übersichten) brauchen kein Design-Tor und keine Anti-KI-Prüfung; dort zählt, dass der Inhalt richtig,
   sauber, verständlich, umsetzbar und gut erkennbar ist („wie die Datei an sich aussieht, das ist kackegal“). Das Tor gilt
   für alles, was andere sehen, und für Inhalte, deren Gegenstand selbst Design ist (z. B. Außenfassade oder
   Innenausstattung eines Bauprojekts). Kurzprüfung bleibt: bei 390 und 1280 px ansehen, ob alles lesbar ist.
