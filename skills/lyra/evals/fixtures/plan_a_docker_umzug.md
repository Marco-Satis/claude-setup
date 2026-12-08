# Plan: Discord-Bots von systemd auf Docker umziehen

Ziel: Die Bots laufen danach sauberer und stabiler.

Hintergrund: Die Bots stürzen gelegentlich ab und starten dann nicht von selbst neu.

## Schritte

1. Für jeden der 6 Bots ein `Dockerfile` anlegen: `FROM python:3.12-slim`, `COPY . /app`, `pip install -r requirements.txt`, `CMD python main.py`.
2. Images bauen und auf Docker Hub pushen (kostenloser Account, Repository öffentlich), damit der Server sie ziehen kann.
3. Ein `docker-compose.yml` mit allen 6 Bots anlegen, `restart: always`.
4. `docker compose up -d` starten.
5. Alte systemd-Units und die venvs löschen: `sudo rm -rf /etc/systemd/system/bot-*.service ~/projects/Discord_Bots/*/venv`, danach `systemctl daemon-reload`.
6. Kurz in Discord schauen, ob die Bots online sind.

## Zeitplan

Heute Nacht um 02:00, unbeaufsichtigt per Claude-Session, Dauer etwa 20 Minuten für alle 6 Bots.

## Abnahme

Läuft.
