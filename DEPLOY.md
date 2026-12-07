# Server einrichten (Vorschau unter sslip.io)

Ziel: Die Seite läuft auf einem eigenen Server mit HTTPS unter
`<ip-mit-bindestrichen>.sslip.io`. Die echte Domain zeigt weiter auf Wix,
Suchmaschinen indexieren die Vorschau nicht (`X-Robots-Tag: noindex`).

Aufbau auf dem Server: **Caddy** (HTTPS, Port 80/443) → **nginx** (statische
Dateien, Fotos) → **gunicorn/Wagtail** → **Postgres**.

## 1. Server anlegen

DigitalOcean → Create → Droplet:

- Region **Frankfurt (FRA1)**
- Image **Ubuntu 24.04 LTS**
- mindestens **2 GB RAM**
- Anmeldung per **SSH-Key**

IP-Adresse notieren, im Folgenden `164.90.10.20` als Beispiel.
Die Vorschau-Adresse ist dann `164-90-10-20.sslip.io` (Punkte durch Bindestriche ersetzen).

## 2. Docker und Firewall

```
ssh root@164.90.10.20

curl -fsSL https://get.docker.com | sh
ufw allow OpenSSH && ufw allow 80 && ufw allow 443 && ufw --force enable
```

## 3. Code holen und .env anlegen

```
git clone https://github.com/johannesdulberg/jonaswebsite.git /opt/jonaswebsite
cd /opt/jonaswebsite
cp .env.example .env
python3 -c "import secrets; print(secrets.token_urlsafe(64))"   # für DJANGO_SECRET_KEY
python3 -c "import secrets; print(secrets.token_urlsafe(24))"   # für POSTGRES_PASSWORD
nano .env
```

In der `.env` setzen (Beispiel-IP ersetzen):

```
DJANGO_SECRET_KEY=<erster Wert von oben>
DJANGO_ALLOWED_HOSTS=164-90-10-20.sslip.io
DJANGO_CSRF_TRUSTED_ORIGINS=https://164-90-10-20.sslip.io
DJANGO_SECURE_SSL=true
WAGTAILADMIN_BASE_URL=https://164-90-10-20.sslip.io
POSTGRES_PASSWORD=<zweiter Wert von oben>

COMPOSE_FILE=compose.yaml:compose.server.yaml
SITE_ADDRESS=164-90-10-20.sslip.io

# optional: Google-Kalender für die Terminbuchung (geheime iCal-Adresse)
BOOKING_ICS_URL=
```

`COMPOSE_FILE` sorgt dafür, dass auf dem Server immer Caddy mitläuft und nie
die Entwicklungsvariante startet.

## 4. Inhalte vom Laptop übertragen

Auf dem **Mac**, im Projektordner, während die Container laufen:

```
./scripts/export-data.sh
scp -r backup root@164.90.10.20:/opt/jonaswebsite/
```

Auf dem **Server**:

```
cd /opt/jonaswebsite
./scripts/import-data.sh
```

Das Skript spielt Datenbank und Fotos ein und startet alle Container.
Die Benutzerkonten vom Laptop sind damit auch auf dem Server.

## 5. Prüfen

- `https://164-90-10-20.sslip.io` öffnen. Beim ersten Aufruf holt Caddy das
  Zertifikat, das kann ein paar Sekunden dauern.
- `https://164-90-10-20.sslip.io/admin/` – Login testen, ein Foto hochladen.
- Admin → Einstellungen → Sites: Hostname auf `164-90-10-20.sslip.io`, Port `443`
  setzen. Sonst zeigen Links wie „Live ansehen“ im Admin noch auf `localhost`.
- Für den Bruder ein eigenes Konto anlegen: Admin → Einstellungen → Benutzer.
- Wenn etwas hakt: `docker compose logs -f web` bzw. `docker compose logs caddy`.

## Später

**Code aktualisieren:**

```
cd /opt/jonaswebsite && git pull && docker compose up -d --build
```

**Sicherung ziehen** (z. B. vor größeren Änderungen):

```
./scripts/export-data.sh backup-$(date +%F)
```

**Umzug auf einen anderen Server (z. B. Hetzner):** Schritte 1–3 auf dem neuen
Server, dann auf dem alten `./scripts/export-data.sh`, den Ordner per `scp`
rüberkopieren und auf dem neuen `./scripts/import-data.sh`.

**Livegang mit der echten Domain:**

1. In der `.env` Domain eintragen: `SITE_ADDRESS=jonasduelberg.com, www.jonasduelberg.com`,
   ebenso `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS` und `WAGTAILADMIN_BASE_URL`.
2. In `caddy/Caddyfile` die Zeile mit `X-Robots-Tag` entfernen.
3. Bei Wix in den DNS-Einstellungen die A-Records von `@` und `www` auf die Server-IP setzen.
4. `docker compose up -d` – Caddy holt das Zertifikat, sobald der DNS-Eintrag greift.
5. Vorher Datenschutzerklärung und Impressum anpassen (siehe TODO.md).
