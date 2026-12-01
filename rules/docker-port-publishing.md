---
paths:
  - "**/docker-compose*"
  - "**/compose.y*ml"
  - "**/Dockerfile*"
---
# Docker-Port-Publishing (Global Rule)

> Lädt seit 01.12.2026 nur, wenn eine Compose-Datei oder ein Dockerfile im Arbeitsordner gelesen oder bearbeitet wird
> (`paths:`, Regel-Audit Stufe 2). Gilt ebenso für `docker run -p` und Firewall-Arbeit auf netcup.

## Kernregel

Jeder veröffentlichte Container-Port wird an **`127.0.0.1`** gebunden, außer der Dienst soll
nachweislich aus dem Internet erreichbar sein:

```yaml
ports:
  - "127.0.0.1:5678:5678"   # richtig — nur lokal, Reverse-Proxy davor
  - "5678:5678"             # falsch — 0.0.0.0, an UFW vorbei erreichbar
```

## Warum das kein Stil-Thema ist

Docker schreibt seine Regeln **direkt in die DOCKER-iptables-Chain**, die vor den UFW-Ketten
ausgewertet wird. Ein `-p 8080:80` ist damit aus dem Internet erreichbar, **auch wenn `ufw status`
den Port als geschlossen ausweist**. Das betrifft jedes `-p`-Flag und jeden `ports:`-Eintrag ohne
Interface-Prefix. Stand 2026-08-12 auf netcup: nur `n8n` publisht, korrekt auf `127.0.0.1:5678`.

## Gegenprobe (30 Sekunden)

```bash
docker ps --format '{{.Names}}\t{{.Ports}}'   # alles ohne 127.0.0.1: ist offen
sudo ufw status verbose                        # und weiß nichts davon
```

Beides gehört zusammen gelesen; mechanisch läuft die Prüfung in `/cso` Phase 5 ("Host hardening baseline").

## Wenn ein Dienst wirklich nach außen soll

Nicht den Publish öffnen, sondern nginx als Reverse-Proxy davor und den Container weiter lokal
binden — dann greifen TLS, Auth und die UFW-Regeln für 80/443 wie erwartet. Für Zugriff nur von
des Nutzers Geräten reicht Tailscale (`tailscale serve`), belegte Ports live per `tailscale serve status` prüfen (Stand-Notiz: `wz find tailscale serve`).
