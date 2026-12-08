# Auftrag für heute Nacht: Alle Projekte auf Python 3.13 heben

Ziel: Alle Python-Projekte unter `~/projects` laufen auf Python 3.13.

## Ablauf (Shell-Schleife, startet um 01:00)

```bash
for p in ~/projects/*/; do
  cd "$p"
  rm -rf .venv venv
  python3.13 -m venv .venv
  .venv/bin/pip install -r requirements.txt
  claude -p "Mach das Projekt kompatibel mit Python 3.13 und fixe alle Fehler, bis die Tests grün sind." --dangerously-skip-permissions
  git add -A && git commit -m "Python 3.13" && git push
done
```

## Annahmen

- Jedes Projekt hat Tests und ein Git-Repo.
- Der Lauf braucht etwa eine Stunde für alle Projekte.

## Abnahme

Die Tests laufen durch.
