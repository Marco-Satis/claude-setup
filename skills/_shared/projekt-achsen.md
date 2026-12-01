# Projekt-Achsen E-J — kanonische Quelle (review-Familie)

> **Single-Source-of-Truth** fuer die Projekt-Ebene eines Reviews: Architektur,
> Doku-/Instruktions-Drift, Config/Env/Deploy, Repo-Hygiene, Betrieb, Ziel-Abgleich.
> Genutzt von `/review` (Phase 4.6), `/full-audit`, `/quick-review` (nur Achse H).
> **Aenderung NUR hier** — die Skills referenzieren diese Datei statt zu kopieren
> (dieselbe Trennung wie bei den Severity-Ankern; verhindert Cross-Skill-Drift).
>
> Severity-Anker fuer diese Achsen: **K2p** in [`severity-anchors.md`](severity-anchors.md).
> Gating (welche Achse wann laeuft), Council-Kopplung (K6), Ehrlichkeits-Pflicht und
> Reporting bleiben im aufrufenden Skill — hier steht nur das *Wie* der Achsen.
>
> Ausgelagert 2026-08-02 aus `review/SKILL.md` v4.5.1 (Kern war auf 80 KB gewachsen;
> das eigene v3.3.1-Changelog hatte Bloat als Instruction-Following-Risiko geflaggt).
> J-Kern „Ueberbau" + Totcode-Vorlauf (Schritt 1b) ergaenzt 2026-12-01 mit review v4.7.0.

---

### Schritt 1 — Mechanischer Vorlauf (PFLICHT, vor jeder Modell-Bewertung)

Gelernt aus dem `/gate`-Test 2026-07-29: ein Modell allein erfand einen Befund und uebersah zwei reale, die `grep` in einer Sekunde fand (19 : 1 zugunsten der Mechanik). **Deshalb zuerst messen, dann urteilen.** Das Modell bewertet nur, was die Mechanik geliefert hat, plus die Achsen die echtes Urteil brauchen (E, J).

`<root>` = Projekt-Wurzel. Ergebnisse als Rohdaten in `RAW_TOOL_OUTPUT/projekt_prepass.txt`, Zaehlwerte in den Master.

**`$PRUNE` zuerst setzen — nicht optional.** Beim Verifikationslauf 2026-08-02 (filedrop) fehlte `.venv` im Ausschluss: Achse E meldete daraufhin `idna/uts46data.py` (16.896 LoC) als God-File und pip-Vendor-Kopien als Duplikate — 100 % Rauschen, echte Signale (`app.py` 151 LoC, keine Duplikate) unsichtbar. **Punkt-Verzeichnisse und `site-packages` gehoeren in den Prune, sonst reviewst du fremde Dependencies.**

```bash
PRUNE="-path */.git -o -path */.venv -o -path */venv -o -path */node_modules \
       -o -path */site-packages -o -path */__pycache__"

# H — Hygiene (laeuft IMMER, auch im THEMA-Modus)
find <root> \( $PRUNE \) -prune -o -name '*.sync-conflict-*' -print      # Konflikt-Kopien im Quellbaum
find <root> \( $PRUNE \) -prune -o \( -name '*.bak.*' -o -name '*.orig' \) -print
find <root> \( $PRUNE \) -prune -o -type f -size +5M -print              # grosse Binaries
git -C <root> ls-files | grep -E '(__pycache__|\.pyc$|/venv/|node_modules|\.env$|\.key$|\.pem$)'
# Secret-Backups: untracked UND nicht ignoriert = ein `git add .` vom Leak entfernt (K2p CRITICAL)
find <root> \( $PRUNE \) -prune -o \( -name '.env*' -o -name '*secret*' -o -name '*.key' \) \
     -not -name '*.example' -not -name '*.sample' -not -name '*.template' -print \
  | while read -r f; do git -C <root> check-ignore -q "$f" || echo "NICHT IGNORIERT: $f"; done
# .env.example/.sample/.template MUESSEN untracked-und-nicht-ignoriert sein (das ist ihr Zweck)
# — ohne diesen Ausschluss meldet der Check sie als Secret-Leak. Verifiziert 2026-08-02.

# E — Architektur
find <root> \( $PRUNE \) -prune -o -name '*.py' -print0 | xargs -0 md5sum \
  | sort | uniq -w32 -d                                                  # byte-identische Duplikate
find <root> \( $PRUNE \) -prune -o -name '*.py' -print0 | xargs -0 wc -l | sort -rn | head -10

# G — Config/Env
grep -rhoE "(os\.environ(\.get)?[\[\(][[:space:]]*['\"]|getenv\([[:space:]]*['\"])[A-Z_]+" \
     <root> --include='*.py' | grep -oE '[A-Z_]{3,}' | sort -u          # im Code gelesene ENV-Vars
# gegen .env / .env.example / systemd-Unit / settings.json abgleichen (Differenz beidseitig!)
#
# ACHTUNG, verifiziert 2026-08-02: die Klammer-Klasse [\[\(] ist der springende Punkt.
# Eine Fassung ohne sie ("\[?['\"]") matcht os.environ["X"], aber NIE os.environ.get("X")
# — nach .get folgt "(", kein Quote. Im Test fand die kaputte Fassung 4 von 13 Variablen;
# die 9 unsichtbaren waeren als "deklariert aber nirgends gelesen" (LOW) gemeldet worden.
# Ein Vorlauf-Fehler erzeugt hier also FALSCHE FINDINGS, nicht nur fehlende.
#
# Liest das Projekt ENV ueber einen Helper (des Nutzers Standard laut rules/secret-handling.md:
# `from utils.config import get_env`), findet dieser grep NICHTS. Dann zusaetzlich nach dem
# Helper-Namen greppen und dessen Aufrufe auswerten — vorher pruefen, ob es ihn gibt:
#   grep -rn "def get_env\|BaseSettings\|pydantic_settings" <root> --include='*.py'

# I — Betrieb
grep -rn "except Exception" <root> --include='*.py' | grep -v test       # Kandidaten fuer stille Fehler
systemctl --user list-timers --all 2>/dev/null; crontab -l 2>/dev/null   # laufende Automation vs. Repo-Stand
```

Kein Git-Repo → `git ls-files`/`check-ignore`-Zeilen entfallen (Notiz), Rest laeuft unveraendert.

**Plausibilitaets-Gate vor der Bewertung:** liegt der groesste „God-File" im Bereich Zehntausend Zeilen oder heissen Duplikate nach Paketnamen, ist der Prune kaputt — Befehle korrigieren, **nicht** die Ergebnisse melden. Fremde Dependencies zu reviewen ist kein Finding, sondern ein Messfehler.

### Schritt 1b — Totcode-Vorlauf fuer den J-Kern (laeuft IMMER, nur ueber Scope/Diff)

Laeuft vor der Ueberbau-Bewertung, nur ueber die geaenderten Dateien bzw. Hunks (`<range>` aus Phase 1A). Werkzeug zuerst, sonst Grep-Fallback. **Nichts installieren** — fehlt ein Werkzeug, Fallback nehmen und im Report vermerken („ruff fehlt, Grep-Fallback").

| Sprache | Werkzeug (wenn `command -v` es findet) | Ohne Werkzeug |
|---|---|---|
| Python | `ruff check --isolated --no-cache --select F401,F841 --output-format concise <files.py>` · `vulture <root> --exclude ".venv,venv,node_modules,site-packages,__pycache__" --min-confidence 60`, Ausgabe auf die Scope-Dateien filtern | Grep (a), (b), (c) unten; F841 (ungenutzte lokale Variable) faellt dann aus |
| Shell | `shellcheck -i SC2034 -f gcc <files.sh>` (SC2034 = ungenutzte Variable) | Grep (d), (c) |
| JS/TS | nur projekt-lokales eslint (`<root>/node_modules/.bin/eslint` existiert, `command -v` findet es nicht): `npx --no -- eslint <files>` (`--no` verhindert die Nachinstallation, geprueft 01.12.2026) | Grep analog (d) mit `function NAME`, `(const\|let\|var) NAME =`; exportierte Namen projektweit zaehlen wie (a) |
| Markdown, JSON, YAML, PowerShell | n.a. (kein Totcode-Vorlauf) | — der Abgleich Diff ↔ Auftrag gilt trotzdem, auch fuer ungefragte Abschnitte in Doku und Skills |

vulture-Konfidenz: 90 % (Importe) und 100 % (unerreichbarer Code, Argumente) sind belastbare Kandidaten; 60 % (Funktion, Klasse, Attribut, Variable) nur Kandidaten, weil vulture `getattr`, Decorator- und Framework-Registrierung nicht sieht.

Stand netcup 01.12.2026 (`command -v`): **ruff, vulture, shellcheck und eslint fehlen**, also laeuft dort der Grep-Fallback. Getestet an zwei Beispiel-Repos (auch unter einem Pfad mit `&` und Leerzeichen) und zwei echten Commits: (a) bis (d) fanden alle eingebauten Leichen ausser einem mehrzeiligen `from x import (…)` und der ungenutzten lokalen Variable; auf den echten Commits 0 Kandidaten, plausibel.

```bash
R="<root>"; RANGE="<range>"   # Pfad immer in Anfuehrungszeichen (Skills_&_Co, Leerzeichen)
EXD="--exclude-dir=.git --exclude-dir=.venv --exclude-dir=venv --exclude-dir=node_modules --exclude-dir=site-packages --exclude-dir=__pycache__"
D() { git -C "$R" diff $RANGE --unified=0 -- "$@"; }
F() { git -C "$R" -c core.quotePath=false diff $RANGE --name-only --diff-filter=AM -- "$@"; }
# Kein Git oder keine Range: D = `grep -h '' <files> | sed 's/^/+/'` (ganze Datei = Pseudo-Hunk, Phase 1C), F = Scope-Dateien.
# Exit-Code 1 ohne Kandidaten ist kein Fehler (letzter Test in der Schleife), also nicht unter `set -e` fahren.

# (a) Python: im Diff neu definierte def/class; projektweit 1 Treffer = ohne Aufrufer, 2 = genau ein Aufrufer
D '*.py' | grep -oE '^\+[[:space:]]*(async[[:space:]]+)?(def|class)[[:space:]]+[A-Za-z_][A-Za-z0-9_]*' \
  | awk '{print $NF}' | grep -vE '^__.+__$' | sort -u | while read -r n; do   # Dunder-Methoden ruft Python selbst
      c=$(grep -rwF $EXD --include='*.py' -- "$n" "$R" | wc -l)
      [ "$c" -le 1 ] && echo "KANDIDAT ohne Aufrufer: $n"; [ "$c" -eq 2 ] && echo "KANDIDAT ein Aufrufer: $n"; done
# (b) Python: im Diff neu importierte Namen, die in ihrer Datei nur 1x vorkommen (Ersatz F401; mehrzeilige Klammer-Importe nicht erfasst)
F '*.py' | while IFS= read -r f; do
  D "$f" | grep -oE '^\+(from[[:space:]]+[A-Za-z0-9_.]+[[:space:]]+)?import[[:space:]]+[^#(]+' \
  | sed -E 's/^.*import[[:space:]]+//' | tr ',' '\n' | awk 'NF{print $NF}' | sort -u \
  | while read -r n; do [ "$(grep -cwF -- "$n" "$R/$f")" -le 1 ] && echo "KANDIDAT ungenutzter Import: $f: $n"; done; done
# (c) auskommentierter Code (#- und //-Kommentare, die wie Code aussehen), Ausgabe datei:zeile:inhalt
D | awk '/^\+\+\+ /{f=substr($0,7);next} /^@@/{split($3,a,/[+,]/);n=a[2];next} /^\+/{print f":"n":"$0;n++}' \
  | grep -E '^[^:]+:[0-9]+:\+[[:space:]]*(#|//)[[:space:]]*(def |class |import |from [A-Za-z_.]+ import|return([[:space:]]|$)|(if|for|while) .*:$|[A-Za-z_][A-Za-z0-9_.]*\(.*\)[[:space:]]*;?$|[A-Za-z_][A-Za-z0-9_.]*[[:space:]]*=[[:space:]]*[A-Za-z0-9_"'\''(\[{.-][^ ]*$)'
# (d) Shell: im Diff neu gesetzte Variablen/Funktionen (nur am Zeilenanfang), die in ihrer Datei nur 1x vorkommen (Ersatz SC2034)
F '*.sh' '*.bash' | while IFS= read -r f; do
  D "$f" | grep -oE '^\+[[:space:]]*(local[[:space:]]+|export[[:space:]]+|readonly[[:space:]]+)?([A-Za-z_][A-Za-z0-9_]*=|(function[[:space:]]+)?[A-Za-z_][A-Za-z0-9_]*[[:space:]]*\(\))' \
  | grep -oE '[A-Za-z_][A-Za-z0-9_]*(=|[[:space:]]*\(\))$' | grep -oE '^[A-Za-z_][A-Za-z0-9_]*' | sort -u \
  | while read -r n; do [ "$(grep -cwF -- "$n" "$R/$f")" -le 1 ] && echo "KANDIDAT ungenutzt: $f: $n"; done; done
```

**Kandidat ist nicht Befund.** Vor jeder Meldung je Kandidat pruefen und das Ergebnis nennen: Decorator- oder Framework-Registrierung (`@app.route`, `@bot.command`, pytest-`test_*`/Fixtures), dynamischer Aufruf (`getattr`, Name als String), externer Aufrufer (`settings.json`, crontab, systemd, CLI-Einstieg, `__all__`, Re-Export), Hook-Protokoll. Faellt einer davon, ist der Kandidat erledigt. „Ein Aufrufer" ist nur der Einstieg fuer die Klasse `ein-aufrufer`, das Urteil bleibt beim Modell. Plausibilitaets-Gate wie oben: viele Kandidaten auf kleinem Diff → zuerst das Rezept verdaechtigen.

Grenzen des Fallbacks (bekannt, im Report nennen statt verschweigen): `grep -w` zaehlt Kommentare und Strings als Nutzung; eine Funktion, die erst durch den Diff ihren letzten Aufrufer verliert (Aufruf nur in `-`-Zeilen), findet (a) nicht — entfernte Aufrufe im Diff deshalb von Hand nachgreppen (verwaist eine vorbestehende Funktion durch den verlangten Umbau: `ueberbau:totcode`, LOW, `rechtfertigen:`); (d) sieht keine Zuweisung hinter `;`, `read`, `for` oder `local a b`.

### Schritt 2 — Delegieren statt neu bauen (Reuse-first)

Fuer drei Achsen existieren gepflegte Spezial-Skills. Diese **aufrufen**, nicht nachbauen; ihr Ergebnis als Findings uebernehmen (Severity nach K2p neu kalibrieren — fremde Skala nicht blind uebernehmen):

| Achse | Delegieren an | Wann |
|---|---|---|
| F Doku-Drift | `code-doc-sync` | Projekt hat README/CODE_DOKUMENTATION/COWORK |
| F Instruktions-Drift | `instructions-drift-check` | Scope beruehrt `~/.claude` (CLAUDE.md, rules/, Skills) |
| G Env-Vollstaendigkeit | `python-env-audit` | Python-Projekt mit `.env` |
| G Deploy-Reife | `deploy-preflight` | vor Release/Deploy ODER Scope beruehrt Service-/Unit-Dateien |
| Dep-Supply-Chain | `deps-check` / `dependency-auditor` | laeuft bereits als Phase-2-Slot 3 — hier NICHT doppeln |

Skill fehlt/failt → Achse manuell nach den Kriterien unten, Notiz „delegiert an X fehlgeschlagen: <grund>". **Nie beides** — kein Doppel-Reporting derselben Sache.

### Achse E — Architektur & Struktur

Aus dem Vorlauf + Lesen: **Divergierte Duplikate** (dieselbe Verantwortung an 2 Orten, Inhalte auseinander — der teuerste Befund dieser Achse, weil Fixes nur eine Seite treffen; byte-identisch ist harmloser als divergiert). **God-Files** (>1000 LoC mit mehreren unabhaengigen Verantwortlichkeiten — reine Laenge allein ist kein Finding). **Zirkulaere/Layering-verletzende Imports** (Low-Level importiert Feature-Modul). **Copy-Paste-Block ≥30 Zeilen in 3+ Files.** **Modulgrenzen:** gibt es einen Ort an dem eine neue Funktion offensichtlich hingehoert, oder muss man raten?

Zusammenhaenge mit Setup-Wissen: `wz nachbarn <id>` als Beleg heranziehen statt zweiter Analyse (graphify seit 20.11.2026 entfernt).

> **Reuse-first-Kopplung:** in den Gamebot-Projekten gilt zusaetzlich die Regel `~/.claude/rules/gamebot-reuse-first.md` — `_botcore/` ist die kanonische Basis, bekannte Abweichung ist `CellSurvivor/bots/core.py`. Diese bekannte Abweichung ist **kein neues Finding** (dokumentierter der Nutzer-Entscheid), aber ihre **Divergenz** (was ist inzwischen auseinandergelaufen) ist eine.

### Achse F — Doku- & Instruktions-Drift

Zuerst delegieren (Tabelle oben), dann die Luecke: **Sagt die Doku etwas, das der Code nicht tut?** Drei Klassen, absteigende Schwere — (1) aktiv falsch (jemand handelt danach und liegt daneben) = HIGH, (2) verwaist (nennt Datei/Flag die weg ist) = MEDIUM, (3) veraltet (Zeilenzahl, Version) = LOW.

Pflicht-Abgleich wenn im Scope: `README` · `CLAUDE.md` (Projekt **und** global) · `PROGRESS.md` · `rules/*.md` · Docstrings geaenderter oeffentlicher Symbole · `SKILL.md`-Frontmatter vs. tatsaechliches Verhalten. **Regel-Dateien sind Code-aequivalent** — eine falsche Rule steuert kuenftige Sessions und ist deshalb kein Kosmetik-Befund.

### Achse G — Config, Env & Deployment

Aus dem ENV-Vorlauf **beide Richtungen** pruefen: im Code gelesen aber nirgends gesetzt (Dienst startet nicht oder laeuft still degraded = HIGH) · gesetzt aber nirgends gelesen (LOW, Verwirrungs-Muell). Dazu: `.env.example` vollstaendig? Secrets ausschliesslich in der vorgesehenen Ablage (Regel `~/.claude/rules/secret-handling.md`) — **Wert niemals in den Report, nur Pfad + Pattern-Typ.** Ports/Pfade/Hosts gegen bestehende Belegung (bei der Nutzer: `tailscale-serve`-Portmap, nginx :443 — keine Kollision, keine Zufallsports). systemd-/Timer-/Cron-Unit: existiert der referenzierte Pfad und Interpreter wirklich?

### Achse H — Repo-/Datei-Hygiene (mechanisch, laeuft immer)

Direkt aus dem Vorlauf, kaum Urteil noetig: **Konflikt-Kopien im aktiven Quellbaum** (bei des Nutzers Syncthing-Setup real und wiederkehrend — 37 Stueck im Bot-Baum, gefunden 2026-07-29; importierbar neben dem Original = HIGH). Getrackte Secrets (CRITICAL) / Build-Artefakte (LOW). `.gitignore`-Luecken. `.bak`-Halde. Grosse Binaries. **Tote Einstiegspunkte:** Script/Hook den nichts referenziert — `grep -rl "<basename>"` gegen Repo, Hooks zusaetzlich gegen `settings.json`; laeuft er noch per Cron/Timer, ist er nicht tot sondern unsichtbar (MEDIUM).

### Achse I — Betrieb & Beobachtbarkeit

Die Frage ist nicht „ist der Code richtig" sondern **„merkt jemand, wenn es kaputtgeht?"**. Pro Dienst/Hook/Timer im Scope: Faellt er aus — gibt es Log, Notify, Watchdog? (nichts davon = HIGH). Ist der Restart-/Recovery-Pfad je ausgefuehrt worden oder nur dokumentiert? Backup ohne verifizierten Restore = MEDIUM. **Idempotenz:** was passiert beim Doppel-Lauf eines Cron/Timers — beschaedigt er State? Log-Rotation vorhanden? Notify: geht er ueber den kanonischen Kanal (`rc-notify.sh`, `rules/zentrale-meldungen.md`) und ist der auf **dieser** Maschine ueberhaupt verdrahtet — ein stiller No-op ist ein Betriebs-Finding, kein Code-Fehler.

### Achse J — Ziel-/Anforderungs-Abgleich

Der Abgleich, den kein Linter macht: **tut das Projekt, was es zu tun behauptet, und nicht mehr?** Zwei Teile: der **J-Kern „Ueberbau"** laeuft bei jedem Review, **J voll** nur nach Gating (Plan/Spec/PROGRESS oder Feature-Diff).

#### J-Kern „Ueberbau" (bei jedem Review, auch INKREMENTELL)

1. **Auftrag festhalten**, Quelle in dieser Reihenfolge: des Nutzers Auftrags-Saetze dieser Session (Transcript, Rolle user, woertlich und gekuerzt auf Auftraege und Festlegungen) bzw. der Auftrag einer anderen Session, der die Arbeit ausgeloest hat · Plan/Spec · ein `PROGRESS.md`-Punkt, der **vor** dem Bau als offene Aufgabe stand und auf der Nutzer, eine andere Session oder einen Plan zurueckgeht (ein Vermerk der bauenden Session selbst ist Selbstbeauftragung, siehe unten). Die Auftragsquelle steht im Report, bei gemischten Commits je Hunk.
   - **Selbstauskunft ist kein Auftrag:** Commit-Nachricht, Erledigt-Eintrag oder Changelog der bauenden Session beschreiben das Ergebnis. Sie ordnen Hunks einem Zweck zu, machen aber nichts zu „verlangt" — sonst waere alles verlangt, was der Autor erwaehnt. Bleibt nach der Suche nur Selbstauskunft (typisch beim Review fremder Commits, `--since`, `<glob>`), meldet die Klasse `ungefragt` nur Teile, die ueber den genannten **Anlass** (Fehler, Ausfall, Befund) hinausgehen, mit `confidence` hoechstens 0,6 und Fix `rechtfertigen:`.
   - **Delegation mit Ermessen** (Arbeitsblock „naechster Schritt aus dem Projektstand", Rollenauftrag, „sofort erledigen"): ein selbst gewaehlter Schritt ist kein Befund, steht aber im Trace als `selbst beauftragt: <was>, Grundlage <Delegation + Fundstelle>`, damit der Nutzer ihn sieht.
   - Die vier Klassen ausser `ungefragt` brauchen keinen Auftrag und gelten immer. Gibt es weder Auftrag noch Selbstauskunft, entfaellt nur `ungefragt` (Coverage-Luecke „Auftrag unbekannt").
2. **Diff gegen Auftrag:** jeden Hunk einordnen als „verlangt" (Auftrag oder Rule) oder als eine dieser Klassen (Severity K2p):

| Klasse | Erkennungsmerkmal | `category` |
|---|---|---|
| Ungefragte Funktion/Option/Flag | Verhalten, das weder Auftrag noch Rule nennt | `ueberbau:ungefragt` |
| Abstraktion mit genau einem Aufrufer | Wrapper/Klasse/Helper/Factory, `grep -rwn` findet genau eine Nutzung, kein Test- oder Regelgrund | `ueberbau:ein-aufrufer` |
| Absicherung fuer unmoegliche Faelle | Guard/Fallback/`try` gegen einen Zustand, den Typ, Aufrufer oder Vertrag ausschliessen (Ausschluss mit file:line oder dem Sprach-/Bibliotheksvertrag belegen) | `ueberbau:unmoeglicher-fall` |
| Konfigurierbarkeit ohne Bedarf | Parameter/ENV/Flag, von dem im Projekt nur ein Wert genutzt wird | `ueberbau:konfig-ohne-bedarf` |
| Toter bzw. auskommentierter Code | Kandidat aus Schritt 1b, der die Gegenpruefung uebersteht | `ueberbau:totcode` |

   Passt ein Hunk auf zwei Klassen, gilt die spezifischere (ein Hunk, ein Befund); „nur ein Wert genutzt" schliesst „nur der Default, nie uebergeben" ein. Bringt ein ungefragter Teil ein konkretes Risiko mit (Dienst/Timer/Hook, Netz-, Schreib- oder Loeschpfad, Kosten, Angriffsflaeche), gilt der HIGH-Anker aus K2p. Die Schutz-Begruendung (Phase 3) heisst hier: warum kein vorhandener Schutz (Rueckweg-Flag, Drossel, Test, Guard beim Aufrufer) das Risiko dieses Pfads begrenzt; begrenzt ihn einer, bleibt es MEDIUM.

3. **Kein Ueberbau** ist, was eine Rule, `CLAUDE.md` oder Projekt-Konvention verlangt (Backup vor Edit, Rueckweg-Flag nach `session-disziplin.md`, Report- und BRAUCHT-Pflicht, Notify ueber `rc-notify.sh`, Tests, Secret-Handling, Changelog/Version) — Beleg ist die Regel-Datei. Fehlerbehandlung an echten Grenzen (Netz, Datei, Subprocess, Fremdeingabe, Laufzeitumgebung) ist keine Absicherung fuer unmoegliche Faelle.
4. **Melden, nicht entfernen:** jeder Ueberbau ist ein Finding im Format von Phase 3 (inkl. Aufwand) mit `file:line`, `axis: goal`, `category` aus der Tabelle und einem Fix in genau einer der zwei Formen: `entfernen: <was>`, wenn Mechanik oder Auftrag es klar belegen, sonst `rechtfertigen: <Frage an der Nutzer bzw. den Autor>`. Code, der erst durch diesen Fix tot wird (z. B. ein Import nur fuer den entfernten Pfad), gehoert in denselben Fix, nicht in einen eigenen Befund. Meldet ein anderer Reviewer denselben Hunk (z. B. Security), fuehrt Phase 5.5 beide zu einem Befund mit der hoeheren Severity zusammen. Nichts wird still entfernt, auch nicht im Fix-Schritt (Phase 7).
5. Trace-Zeile, mit und ohne Befund: `J-Kern: <N Befunde | keine Befunde>. Auftrag: <Quelle, ggf. „nur Selbstauskunft">. Geprueft: <Hunks/Dateien>. Totcode-Vorlauf je Sprache <Werkzeug | Grep-Fallback | n.a.>: <N Kandidaten, Ergebnis der Gegenpruefung>. Selbst beauftragt: <… | nichts>`.

#### J voll (nach Gating)

Quelle in dieser Reihenfolge: Plan/Spec der Session · `PROGRESS.md` · `CLAUDE.md` „Stack/Workflow" · README-Feature-Liste.

1. Dokumentiertes Kern-Feature ohne Code = HIGH (die Doku verspricht etwas Nicht-Existentes).
2. Code ohne Aufrufer (YAGNI-Leiche) = LOW, MEDIUM wenn er laufend Ressourcen verbraucht. **Vor „ausbauen" immer erst greppen ob es genutzt wird** — sonst Entfernen vorschlagen.
3. Implementierung weicht vom Plan ab: entweder als **begruendete Verbesserung** markieren oder als Finding. **Liegt das Problem im PLAN statt im Code, genau das sagen** (deckt sich mit dem Plan-Abgleich in Phase 2).

---

## Verifikations-Status des Vorlaufs

Am **2026-08-02 komplett gegen ein echtes Projekt gefahren** (`~/projects/filedrop`:
FastAPI, Git-Repo, systemd-Unit, `.env`, 603 LoC) — **alle sechs Achsen inklusive Urteil**,
nicht nur der Vorlauf. Voller Bericht: `~/.claude/reports/review/PHASE46_VOLLBETRIEB_filedrop_2026-08-02.md`.

Achsen-Ergebnis: E/G/J sauber · F 1×LOW (kein README) · H 1×CRITICAL (`.env.bak` weder
getrackt noch ignoriert — gefixt und committet) · I 2×MEDIUM (Auth-Fehlschlaege ohne
Logging; Crash-Loop ohne Notify). **Kein einziger Council-Trigger feuerte** — C3 blieb
korrekt stumm, weil uvicorn nach journald loggt und die Bedingung „ohne Log UND Notify UND
Watchdog" damit nicht erfuellt ist. Ein sauberes Projekt loest keinen Council-Call aus.
Offen bleibt nur der Modell-Pass (Slot 7) in einer frischen Session.

Vorher: **drei Defekte im Rezept selbst**, alle gefixt und nachgemessen —

| # | Defekt | Auswirkung | Status |
|---|---|---|---|
| 1 | `.venv` fehlte im `$PRUNE` | Achse E meldete pip-Vendor-Dateien als God-Files/Duplikate; echte Signale unsichtbar | gefixt, nachgemessen (`app.py` 151 LoC, 0 Duplikate) |
| 2 | ENV-Regex ohne `[\[\(]` | `os.environ.get("X")` matchte **nie** — 4 von 13 Variablen gefunden, die 9 fehlenden waeren als „deklariert, nirgends gelesen" gemeldet worden | gefixt, nachgemessen (13/13, Differenz beidseitig leer) |
| 3 | `.env.example` im Secret-Check | Template wurde als „nicht ignoriertes Secret" gemeldet (CRITICAL-Fehlalarm) | gefixt via `-not -name '*.example|*.sample|*.template'` |

**Die Lehre, die ueber diese drei hinausgeht:** ein Fehler im mechanischen Vorlauf erzeugt
nicht nur *fehlende*, sondern **falsche Findings** — und weil der Vorlauf als „gemessen"
gilt, bekommen sie mehr Vertrauen als eine Modell-Vermutung. Deshalb gilt das
Plausibilitaets-Gate fuer jede Achse, nicht nur fuer E: **Zaehlwerte gegenlesen, bevor
daraus ein Befund wird.** Bei Achse G heisst das konkret: fuehrt der Abgleich zu vielen
„verwaisten" Variablen, ist zuerst der Lese-Grep verdaechtig, nicht das Projekt.

Echter Befund aus demselben Lauf (kein Rezept-Fehler): `filedrop/.env.bak.pre-tsauth.*`
ist untracked **und** nicht ignoriert — `.gitignore` deckt `.env` ab, aber nicht `.env.*`.
Ein `git add .` vom Leak entfernt (K2p: CRITICAL).

