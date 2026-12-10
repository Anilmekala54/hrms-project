# Deploying the HRMS

A step-by-step guide for putting the HRMS on the internet on **one Ubuntu server**
with your own domain, HTTPS and nightly database backups.

```
 Browser ──HTTPS──▶ Nginx ──┬── /            → React app (static files in /var/www/hrms)
                            └── /api/...     → FastAPI (uvicorn on 127.0.0.1:8000) ──▶ MySQL
```

Only Nginx is reachable from the internet. FastAPI and MySQL listen on the
server itself (`127.0.0.1`) only.

**Files used by this guide** (in the `deploy/` folder):

| File | Goes to |
|---|---|
| `deploy/nginx/hrms.conf` | `/etc/nginx/sites-available/hrms` |
| `deploy/systemd/hrms-api.service` | `/etc/systemd/system/hrms-api.service` |
| `deploy/backup/backup-mysql.sh` | `/usr/local/bin/hrms-backup` |

Throughout, replace **`hrms.example.com`** with your real domain and
**`SERVER_IP`** with your server's IP address.

---

## 0. What you need

- A VPS running **Ubuntu 24.04 LTS** with at least **2 GB RAM** (MySQL needs it), from any provider.
- A **domain** (or sub-domain such as `hrms.yourcompany.com`) whose DNS you can edit.
- SSH access to the server as a user with `sudo`.
- The project in a **private** GitHub repository (see step 5).

## 1. Point your domain at the server

In your domain provider's DNS settings, add an **A record**:

| Type | Name | Value |
|---|---|---|
| A | `hrms` (or `@` for the root domain) | `SERVER_IP` |

DNS can take from a few minutes to a few hours. Check with `ping hrms.example.com`.

## 2. Prepare the server

```bash
sudo apt update && sudo apt upgrade -y

# Firewall: allow only SSH and web traffic
sudo ufw allow OpenSSH
sudo ufw allow 'Nginx Full'      # run after installing nginx in step 3 if this errors
sudo ufw enable

# A dedicated system user that runs the API (no login, no sudo)
sudo adduser --system --group --home /opt/hrms hrms
```

## 3. Install the software

```bash
# Web server, database, Git, HTTPS tool
sudo apt install -y nginx mysql-server git certbot python3-certbot-nginx

# Python 3.14 (the version the project is developed and tested with)
sudo apt install -y software-properties-common
sudo add-apt-repository -y ppa:deadsnakes/ppa
sudo apt install -y python3.14 python3.14-venv

# Node.js 24 (only needed to build the frontend; you can instead build on your PC, see step 8)
curl -fsSL https://deb.nodesource.com/setup_24.x | sudo -E bash -
sudo apt install -y nodejs

sudo ufw allow 'Nginx Full'
```

## 4. Set up MySQL

```bash
sudo mysql_secure_installation     # answer Y to the security questions
sudo mysql
```

In the MySQL prompt, with your own strong passwords:

```sql
CREATE DATABASE hrms_db CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;

-- The app's user: full rights on this ONE database only (never use root)
CREATE USER 'hrms'@'localhost' IDENTIFIED BY 'CHANGE-ME-app-password';
GRANT ALL PRIVILEGES ON hrms_db.* TO 'hrms'@'localhost';

-- A read-only user for backups
CREATE USER 'hrms_backup'@'localhost' IDENTIFIED BY 'CHANGE-ME-backup-password';
GRANT SELECT, SHOW VIEW, TRIGGER, LOCK TABLES, EVENT ON hrms_db.* TO 'hrms_backup'@'localhost';

FLUSH PRIVILEGES;
EXIT;
```

> Use passwords without `@`, `:`, `/` or `%`, or URL-encode them, because they go into `DATABASE_URL`.

## 5. Get the code onto the server

On your **PC**, if the project is not on GitHub yet, see [Putting the project on GitHub](#putting-the-project-on-github).
Then on the **server**:

```bash
sudo -u hrms git clone https://github.com/YOUR-ACCOUNT/hrms.git /opt/hrms/app
```

For a private repository, GitHub asks for a username and a **personal access token**
(GitHub → Settings → Developer settings → Fine-grained tokens, read-only access to this repo).

All config files in `deploy/` assume the code is in `/opt/hrms/app`. If you choose a different
folder, update the paths in `hrms-api.service`.

## 6. Set up the backend

```bash
cd /opt/hrms/app/backend
sudo -u hrms python3.14 -m venv venv
sudo -u hrms venv/bin/pip install -r requirements.txt

# Production settings: start from the template
sudo -u hrms cp .env.example .env
sudo -u hrms chmod 600 .env        # only the hrms user can read it
python3.14 -c "import secrets; print(secrets.token_urlsafe(64))"   # copy this for JWT_SECRET_KEY
sudo -u hrms nano .env
```

Set these values in `.env`:

```ini
ENVIRONMENT=production
DATABASE_URL=mysql+pymysql://hrms:CHANGE-ME-app-password@localhost:3306/hrms_db
JWT_SECRET_KEY=<the long random value you just generated: NOT the one from your PC>
BCRYPT_ROUNDS=12
CORS_ORIGINS=https://hrms.example.com
SQL_ECHO=false
FRONTEND_URL=https://hrms.example.com
# Email for Admin password recovery: see ACCOUNT_SECURITY.md, section 2
SMTP_ENABLED=false
```

`ENVIRONMENT=production` makes the API **refuse to start** if something is unsafe
(localhost in `CORS_ORIGINS`, SQL logging on, weak hashing) and hides `/docs`.

Create the tables, your admin account and (optionally) the starter departments:

```bash
sudo -u hrms venv/bin/alembic upgrade head
sudo -u hrms venv/bin/python -m scripts.create_admin --email admin@yourcompany.com
sudo -u hrms venv/bin/python -m scripts.seed_departments     # optional
sudo -u hrms venv/bin/python -m scripts.seed_designations    # optional
sudo -u hrms venv/bin/python -m scripts.seed_holidays        # optional (edit the list first)
```

## 7. Run the API as a service

```bash
sudo cp /opt/hrms/app/deploy/systemd/hrms-api.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now hrms-api

sudo systemctl status hrms-api          # should say "active (running)"
curl http://127.0.0.1:8000/health/db    # {"status":"success",...}
```

The API now starts on boot and restarts automatically if it crashes.
Logs: `sudo journalctl -u hrms-api -f`.

## 8. Build and publish the frontend

**Option A, build on the server:**

```bash
cd /opt/hrms/app/frontend
sudo -u hrms npm ci
sudo -u hrms npm run build
sudo mkdir -p /var/www/hrms
sudo rsync -a --delete dist/ /var/www/hrms/
```

**Option B, build on your PC** (no Node.js on the server): in `frontend`, run
`npm run build` in PowerShell, then copy the
`dist` folder's contents to `/var/www/hrms` on the server (for example with WinSCP).

The frontend calls the API at `/api` on the same domain, so no API address is needed at build time.
The company name (dotsoftsolutions) is built in; set `VITE_COMPANY_NAME` only to show a different name.

## 9. Configure Nginx

```bash
sudo cp /opt/hrms/app/deploy/nginx/hrms.conf /etc/nginx/sites-available/hrms
sudo sed -i 's/hrms.example.com/YOUR-REAL-DOMAIN/' /etc/nginx/sites-available/hrms
sudo ln -s /etc/nginx/sites-available/hrms /etc/nginx/sites-enabled/
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl reload nginx
```

Open `http://hrms.example.com`. You should see the Sign in page.

What this config does: serves the app, forwards `/api` to FastAPI, limits login
attempts to 5 per minute per IP (429 after that), sets security headers
(no framing, strict content policy), caches built assets for a year and never caches
`index.html`, `sw.js` or `manifest.webmanifest` (so the installed app updates after a deploy).

## 9b. The installable app (PWA)

The HRMS can be installed on phones and PCs like an app. Nothing extra needs to be
installed on the server, but:

- **HTTPS is required.** Phones only offer "Install" on `https://` sites, so finish step 10.
  (The only exception is `http://localhost` / `http://127.0.0.1` on the same PC, for testing.)
- The domain is not built into the app: the same build works on any domain.
- The service worker (`/sw.js`) stores **only the app's own files** (HTML, JavaScript,
  CSS, icons). It never stores `/api` answers, so attendance, leave and employee
  data always come from the server. API answers are also sent with `Cache-Control: no-store`.
- With no internet the app opens, shows an "offline" message, and disables Check in /
  Check out and other actions. Nothing is saved offline and sent later.
- After a deploy, open users see "A new version of HRMS is available" with **Refresh**
  and **Later** buttons. The page is never reloaded on its own.

Check after going live (on a PC, in Chrome or Edge): open the site, press **F12** →
**Application** → **Manifest** (no errors shown) and **Service workers** (`sw.js` is
"activated and running").

**How users install it**

| Device | Steps |
|---|---|
| Android (Chrome) | Open the site → menu **⋮** → **Install app** (or **Add to Home screen**). Signed-in users also see **Install HRMS app** in the account menu. |
| iPhone / iPad (Safari) | Open the site in **Safari** → **Share** button → **Add to Home Screen** → **Add**. The app shows these steps when the user taps **Install HRMS app**. |
| Windows / Mac (Chrome or Edge) | Install icon at the right end of the address bar, or **Install HRMS app** in the account menu. |

To remove it: long-press the icon → Uninstall / Remove App (phones), or the app's
**⋯** menu → Uninstall (PC). Signing out of the app does not uninstall it.

## 10. Turn on HTTPS

```bash
sudo certbot --nginx -d hrms.example.com
# choose to redirect HTTP to HTTPS when asked
sudo certbot renew --dry-run          # certificates renew automatically; this checks it works
```

Then:

1. In `/etc/nginx/sites-available/hrms`, **uncomment** the `Strict-Transport-Security` line
   and run `sudo nginx -t && sudo systemctl reload nginx`.
2. Open `https://hrms.example.com` and sign in.

## 11. Nightly backups

```bash
# Install the script
sudo cp /opt/hrms/app/deploy/backup/backup-mysql.sh /usr/local/bin/hrms-backup
sudo chmod 750 /usr/local/bin/hrms-backup

# Credentials for the read-only backup user (step 4)
sudo mkdir -p /etc/hrms
sudo tee /etc/hrms/backup.cnf > /dev/null <<'EOF'
[client]
user=hrms_backup
password=CHANGE-ME-backup-password
EOF
sudo chmod 600 /etc/hrms/backup.cnf

# Test it now
sudo /usr/local/bin/hrms-backup         # "Backup written: /var/backups/hrms/hrms_db_....sql.gz"

# Run every night at 02:30
echo '30 2 * * * root /usr/local/bin/hrms-backup >> /var/log/hrms-backup.log 2>&1' | sudo tee /etc/cron.d/hrms-backup
```

Backups are kept for **14 days** in `/var/backups/hrms` (change with `KEEP_DAYS`).

**Keep a copy somewhere else.** A backup on the same server is lost if the server is.
Copy `/var/backups/hrms` off the server regularly: your provider's backup or snapshot
feature, or a tool such as `rclone` to cloud storage.

**Practise a restore** before you need one. Restore into a scratch database and check the data:

```bash
sudo mysql -e "CREATE DATABASE hrms_restore_check"
gunzip < /var/backups/hrms/hrms_db_YYYY-MM-DD_HHMMSS.sql.gz | sudo mysql hrms_restore_check
sudo mysql -e "SELECT COUNT(*) FROM hrms_restore_check.employees"
sudo mysql -e "DROP DATABASE hrms_restore_check"
```

To restore for real (this **replaces** current data): stop the API, restore into
`hrms_db` the same way, then start the API again.

---

## Updating to a new version

```bash
sudo /usr/local/bin/hrms-backup                      # 1. always back up first
cd /opt/hrms/app
sudo -u hrms git pull                                # 2. get the new code
cd backend
sudo -u hrms venv/bin/pip install -r requirements.txt
sudo -u hrms venv/bin/alembic upgrade head           # 3. apply database changes
sudo systemctl restart hrms-api                      # 4. restart the API
cd ../frontend                                       # 5. rebuild the frontend
sudo -u hrms npm ci && sudo -u hrms npm run build
sudo rsync -a --delete dist/ /var/www/hrms/
```

Run the automated tests on your PC (`pytest` in `backend`) before every update.

---

## Go-live checklist

- [ ] `ENVIRONMENT=production` and a **new** `JWT_SECRET_KEY` on the server
- [ ] The database user is `hrms`, not `root`; `.env` is `chmod 600`
- [ ] `https://hrms.example.com/docs` returns **404**
- [ ] `http://` redirects to `https://`; the HSTS line is enabled
- [ ] `sudo ufw status` shows only OpenSSH and Nginx Full
- [ ] A backup was made **and a restore was tested**; backups are copied off the server
- [ ] The manual checklist in `TESTING.md` passes against the live site
- [ ] Your admin password is strong and not shared
- [ ] SMTP is set up and **Forgot password?** delivers an email (ACCOUNT_SECURITY.md, section 2)
- [ ] `FRONTEND_URL` is the real `https://` address
- [ ] The app installs on one real Android phone and one real iPhone, and Check in works from the installed app (section 9b)

---

## Putting the project on GitHub

On your PC, in the `hrms-project` folder (PowerShell):

```powershell
git init
git add .
git status          # check: no .env, venv, node_modules or dist in the list
git commit -m "HRMS version 1"
```

Create an **empty private** repository on GitHub, then:

```powershell
git remote add origin https://github.com/YOUR-ACCOUNT/hrms.git
git branch -M main
git push -u origin main
```

The `.gitignore` files keep secrets (`.env`), virtual environments, `node_modules`,
builds and backups out of Git. `.gitattributes` keeps Linux line endings in the
deploy scripts even though you edit them on Windows.

---

## Troubleshooting

| Symptom | Check |
|---|---|
| **502 Bad Gateway** | The API is not running: `sudo systemctl status hrms-api`, then `sudo journalctl -u hrms-api -n 50` |
| API won't start: "CORS_ORIGINS must list your real domain" | `.env` still has localhost; set `CORS_ORIGINS=https://your-domain` |
| API won't start: "Field required" | A required value (`DATABASE_URL`, `JWT_SECRET_KEY`) is missing in `.env` |
| `/health/db` says "Database is not reachable" | Wrong DB password or MySQL stopped; the exact reason is in `journalctl -u hrms-api` |
| Pages other than `/` show Nginx 404 after refresh | The `try_files ... /index.html` line is missing from the Nginx config |
| Phone shows no "Install" option | The site must be opened over `https://`; on iPhone it must be opened in Safari |
| Users still see the old version after a deploy | They tap **Refresh** on the "new version" message, or close and reopen the app; check that `sw.js` is not cached (section 9) |
| Sign in returns **429** | Too many login attempts from one IP; wait a minute |
| Everyone was signed out | `JWT_SECRET_KEY` changed, or tokens simply expired (60 min) |
| Certificate errors | `sudo certbot renew --dry-run`; check DNS still points at the server |
