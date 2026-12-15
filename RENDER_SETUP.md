# CineStreak v0.9.7.1 — private beta deployment

This is a separate source-only project. Do not use your local development repository or database as the deployment repository. Production starts with an empty database, closed registration, and no ranking snapshots. All local accounts, passwords, private chats and viewing history stay on your laptop. No paid resources or custom domains are required for this small beta; free plan limits and terms still apply.

## 1. Local release gate

In D:\CineStreak with the existing virtual environment active, run `python manage.py check`, `python manage.py makemigrations --check --dry-run`, `python manage.py test core accounts library`, `python -m pip check`. Expected 284 tests. Do not continue on failures. Run the provided exporter from the original project directory, then unzip the new archive into D:\CineStreak_Cloud. This exporter verifies all 225 source files against released or specifically reviewed hashes and applies a separate cloud-only overlay; it does not modify the original project.

In the exported directory create a new virtual environment (Python 3.12), install requirements and test the exported project against an isolated in-memory SQLite database:

```powershell
cd D:\CineStreak_Cloud
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py check --settings=config.test_settings
python manage.py makemigrations --check --dry-run --settings=config.test_settings
python manage.py test core accounts library --settings=config.test_settings
python -m pip check
```

Expected 289 tests (284 existing + 5 new). This SQLite suite is not proof of PostgreSQL compatibility. Keep the exported directory separate.

## 2. Neon — dedicated empty PostgreSQL database

1. Sign up at https://console.neon.tech/ and choose Free, with no paid plan or add-ons. Create a new project named cinestreak-beta. Choose the available region closest to the Render region selected below (Singapore if available on both; otherwise choose the closest common region). Set a separate database role/password. Do not reuse production databases from other projects.
2. In Connect, copy the **direct connection string** (pooling off), in `postgresql://...` format. Do not send this in chat, screenshots, terminal history or GitHub. The app verifies the Neon server certificate, requires TLS and channel binding, and uses short-lived DB connections. The parser accepts Neon `*.neon.tech` hostnames and standard SSL/channel binding parameters only.
3. Leave the connection string in a secure password manager; it will be entered privately into Render's Environment settings. Check the free plan's storage, compute, egress and backup limits. Do not choose paid upgrades.

## 3. GitHub — new private repository

Create a new **private**, empty repo `cinestreak-beta` at https://github.com/new (no README/initial files). In the EXPORTED folder, not D:\CineStreak:

```powershell
cd D:\CineStreak_Cloud
git init -b main
git add .
git diff --cached --stat
git status --short
```

Inspect the staged file list before committing. It must contain source and docs only, no database, .venv, token, private env, backups, personal data or dumps. Then:

```powershell
git commit -m "Prepare CineStreak private beta v0.9.7.1"
git remote add origin https://github.com/YOUR_USERNAME/cinestreak-beta.git
git push -u origin main
```

Replace YOUR_USERNAME with your GitHub username. Sign in via Git Credential Manager if prompted. Do not use a token in the remote URL. Keep the repository private.

## 4. Render — Free Web Service only

At https://dashboard.render.com/ choose New > Web Service, connect GitHub, choose the private repo. Select Python runtime, main branch, Free instance, closest available region to Neon. No disk, paid database, paid workspace or add-ons. Disable automatic deployment initially if desired.

- Build command: `bash render_build.sh`
- Start command: `bash render_start.sh`
- Health check path: `/healthz/`
- Environment variables (secret values entered in Render UI, NOT committed):
  - `DATABASE_URL`: copied Neon direct connection string
  - `TMDB_READ_TOKEN`: your existing valid TMDB API Read Access Token (not API key)
  - `CINESTREAK_SECRET_KEY`: unique random secret, generate using `python -c "import secrets; print(secrets.token_urlsafe(64))"` privately; don't share output
  - `PYTHON_VERSION`: `3.12.16` (current Python 3.12 security release as of 15 December 2026; confirm Render supports it before deployment)

Render supplies `RENDER_EXTERNAL_HOSTNAME` automatically. The app uses that hostname for allowed hosts and CSRF. No custom domain needed. Build installs dependencies and collects static files. Startup migrates PostgreSQL and starts a single Gunicorn worker with 4 threads. No paid pre-deploy command or shell is needed. Health check is process-only, intentionally avoids waking Neon on each probe. If build fails, inspect logs and redact secrets before sharing; don't turn off TLS or authentication to bypass it.

Render Free sleeps after inactivity; cold starts are expected. The filesystem is temporary, so public API caches and rate-limit counters are disposable. The account data, avatars, sessions, logs, and chart snapshots live in Neon; refresh snapshots manually. Request limiting is a small single-instance beta guard, not a distributed security solution. It ignores unverified forwarding addresses; shared proxy login limits can affect multiple users. Rate counters reset on restart. Do not open public registration yet.

## 5. Create cloud administrator and charts

After the Render service is live, from D:\CineStreak_Cloud with its venv active:

```powershell
python cloud_owner.py createsuperuser
python cloud_owner.py refresh_rankings --limit 250
```

The helper privately prompts for the Neon connection string, hostname (no scheme) and, only for chart refresh, TMDB token. It never writes these to disk. Your local admin does not migrate. Use a different strong password for the cloud admin. If chart refresh fails, the prior snapshot for that format remains. Cached chart reads may lag a refresh by up to 60 seconds. You may later refresh with --limit 1000, observing API limits. No scheduled refresh yet.

Visit `https://YOUR_ASSIGNED_HOST/admin/`, sign in, create a few ordinary users via Users > Add user (not staff or superusers). Give each tester their own unique credentials securely. Closed registration returns 403 by design; account creation through admin is intentional. Do not share the admin login. The homepage, install page and public HTTPS address can still be opened by visitors. This is not an IP-restricted or invitation-token-gated site.

## 6. Live acceptance and privacy gates

Before inviting friends: verify HTTPS, `/healthz/`, `/install/`, admin login, signup closed, normal user login, Discover, movie and series search, episode tracking, privacy/blocking, messages, ratings, rank lookup, signout, PWA install and Back/Forward. Test two distinct ordinary users; verify access controls, static assets and avatar visibility. Redeploy and confirm the test accounts, streaks, chat, avatars and rankings persist. Test on real phones. Review TMDB attribution/logo and permission for the intended noncommercial use. Add a privacy notice describing collected account data, watch activity, chat, hosting and deletion/contact procedure before inviting testers. Tell testers it's a beta and do not ask them to enter sensitive information.

Backup: Neon Free restore history is limited. Before accepting meaningful real data, use `pg_dump` with a direct Neon connection and TLS verification, storing the dump outside the repo on encrypted private storage. Use a password prompt or secure PostgreSQL passfile; avoid URLs/passwords in shell history or command arguments. Test a restore to a separate disposable database/branch. The existing SQLite backup command is for local development only and must not be used against Neon. No automatic database backup or restore has been verified in this package.

Check Render and Neon usage dashboards regularly, and stop/suspend the beta before exceeding free quotas. Do not enable paid upgrades, keepalive pings, or add payment details for a strict zero-budget experiment. Free-tier policies can change; Render may charge overages when a payment method is present. No guaranteed 24/7 availability.

Official docs: https://render.com/docs/free ; https://render.com/docs/deploy-django ; https://render.com/docs/environment-variables ; https://render.com/docs/health-checks ; https://neon.com/pricing ; https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/ ; https://developer.themoviedb.org/docs/faq
