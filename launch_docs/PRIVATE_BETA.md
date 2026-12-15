# CineStreak — private beta runbook

## 1. Local acceptance (Windows)

Use your existing virtual environment. Stop on failures; do not skip failed tests.

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test accounts library
python -m pip check
python -m pip freeze > requirements-beta.txt
```

Inspect requirements-beta.txt before sharing it: remove local path references and
any credentials in dependency URLs; do not upload .venv or local secrets. Use
supported security-patched Django and Pillow versions and test upgrades before deployment.

Make a separate protected local database backup. Choose a private directory on a
trusted disk (not public, shared, or committed); the script never overwrites.

```powershell
New-Item -ItemType Directory -Force D:\CineStreakPrivateBackups
python .\launch_docs\backup_sqlite.py .\db.sqlite3 "D:\CineStreakPrivateBackups\cine-$(Get-Date -Format yyyyMMdd-HHmmss).sqlite3"
```

Restrict Windows folder access to authorized accounts. Backups contain private
account data, messages, password hashes and uploaded avatars (stored in the DB).
Keep encrypted off-host copies and test restores using an isolated database.
Never overwrite a running production database. Recovery requires stopping the
app and workers, restoring to a NEW database path, checking integrity and
migrations, then switching the configured path and restarting.

## 2. Choose hosting before publishing

Reference target: one Linux host, one app instance on persistent storage, HTTPS
reverse proxy, production WSGI server. SQLite is for a limited invite-only beta,
not multi-host deployment. A managed host is acceptable if it supports durable
private storage and correctly configured proxy headers. No host has been chosen.
For multiple instances, migrate to PostgreSQL and a shared rate limiter/cache.
Do not serve the source tree, project directory, database, or private storage.

Upload only application source and reviewed requirements. Exclude development
DB, backups, local caches, .env, .venv, Git secrets and downloaded update ZIPs.
The initial Django scaffold (manage.py, config/settings.py, config/wsgi.py,
config/urls.py) must come from your real project, not an overlay of patch ZIPs.
Create a fresh production DB; do not transfer local accounts by default.

Configure these via the host's secret/environment manager (examples are not secrets):

| Name | Value |
|---|---|
| DJANGO_SETTINGS_MODULE | config.production |
| CINESTREAK_SECRET_KEY | unique cryptographic random secret, >=50 chars |
| CINESTREAK_ALLOWED_HOSTS | your exact deployed hostname(s), comma separated |
| TMDB_READ_TOKEN | authorized API read token |
| CINESTREAK_DB_PATH | absolute persistent path, e.g. /srv/cinestreak-private/app.sqlite3 |
| CINESTREAK_LOCAL_DIR | absolute private cache directory, e.g. /srv/cinestreak-private/cache |
| CINESTREAK_TRUST_HTTPS_PROXY | 1 ONLY with trusted proxy configured as below |
| CINESTREAK_TRUST_CLIENT_IP_PROXY | 1 ONLY with trusted proxy configured as below |

Generate a secret on a private terminal (do not paste it in chat or source):
`python -c "import secrets; print(secrets.token_urlsafe(64))"`.
Create private directories first, owned by the application OS user, permissions
0700 on Linux. Keep application database/cache separate from served directories.

Reverse proxy requirements: accept only configured hostnames, terminate TLS,
redirect HTTP to HTTPS, forward Host, overwrite X-Forwarded-Proto with the real
scheme and X-CineStreak-Client-IP with the real client IP (single valid address).
Strip untrusted forwarding headers. Block direct public access to the WSGI port.
If using another upstream proxy, configure the trusted chain at the edge before
forwarding the client address; do not pass arbitrary X-Forwarded-For values.
Do NOT set either trust flag without these controls. Without client-IP forwarding,
all users behind a proxy may share its rate limit. Never disable CSRF or TLS.

## 3. Initialize on the selected host

After reviewing requirements and activating the host virtual environment:

```bash
python -m pip install -r requirements-beta.txt
python -m pip install gunicorn
python -m pip check
python manage.py check --deploy --settings=config.production
python manage.py migrate --settings=config.production
python manage.py collectstatic --noinput --settings=config.production
python manage.py createsuperuser --settings=config.production
python manage.py beta_preflight --settings=config.production
```

Review all deploy warnings. HSTS remains deliberately short until HTTPS is
verified; don't enable preload or subdomain coverage without understanding the
consequences. Serve collected static files at /static/ through the proxy. Restrict
admin access to trusted operators, preferably with host/edge MFA or VPN.

Example Linux WSGI command (only after configuring the proxy and environment):

```bash
gunicorn config.wsgi:application --bind 127.0.0.1:8001 --workers 1 --threads 4 --timeout 60
```

Use a host process manager, restart policy and restricted service account. This
command assumes the normal Django scaffold exists and is not a public launch.
Test workload before changing worker counts; existing TMDB concurrency locks
are per process. Set edge timeouts, request/body limits and abuse protections.

## 4. What v0.9.4 controls actually do

Production middleware limits account and admin login POST requests to 12 per
5-minute fixed window per client IP (combined), and selected catalogue GET/HEAD
routes to 180 per minute per client IP. Shared SQLite counters serialize writes
on one host. HMAC-derived keys avoid storing raw IPs in the counter database.
Expired counters are deleted on subsequent requests. Fixed-window limits permit
bursts at boundaries and shared NAT users share quotas. Invalid IP or unavailable
counter DB returns 503; exceeded quota returns 429 with Retry-After. These are
not distributed abuse protection, MFA, bot detection or a complete security audit.
The local development server does not enable this middleware by default.

## 5. Private beta acceptance gates

- Local full suite passes; repeat after configuring the actual host.
- On HTTPS: login/logout, admin and CSRF work; cookies Secure; no debug traceback;
  HTTP redirects once; invalid Host rejected; static assets load.
- Verify registration is closed; create ordinary beta accounts via production admin.
- With two ordinary users, check privacy, blocks, messages, reported content and
  unauthorized direct URL access. Verify login and catalogue limits on staging.
- Test one-letter search, unranked title search, episode tracking, profile and rank
  charts on mobile and desktop. Record cold and warm page timing; simulate API
  outage without disabling TLS. Check no credentials leak to browser or logs.
- Verify backup and isolated restore, host restart persistence, capacity and
  operator access. Set up protected logging and error alerts; never log secrets.
- Confirm TMDB use rights, visible attribution/logo and actual privacy notices;
  agree to beta participation, retention, deletion and moderation procedures.
  IMDb data is not imported. Don't claim licensed IMDb rankings.
- Keep registration closed until abuse prevention, account recovery/deletion,
  moderation and privacy requirements are met. Invite a small trusted group first.

References:
https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/
https://docs.djangoproject.com/en/5.2/howto/deployment/wsgi/
https://developer.themoviedb.org/docs/faq

The preflight checks local settings, migrations, route names, collected assets,
admin existence and rate-limit storage. It cannot verify public TLS, hosting,
external permissions, load, or full application security.
