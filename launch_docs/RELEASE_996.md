# CineStreak v0.9.9.6 — private-beta reliability pass

Base: fdcbb3e (v0.9.9.5), reconstructed from the supplied v0.9.9.2 source and the three subsequent incremental updates. Do not apply on top of unrelated local changes. This patch changes no database models, migrations, dependencies, credentials, email or registration flags. It is not a public registration switch.

## Changes

- Typeahead reads now have a 12-second browser deadline, including response parsing. The existing single in-flight request/latest queued query design is retained; stale results cannot replace current suggestions. The deadline releases the browser queue, not necessarily an already-running backend request. Cached matches remain available on failures; duplicate catalog writes removed.
- Discover shelves and daily edition reads have a 12-second deadline; submitted search has a 15-second deadline and preserves saved results on failures. Existing bounded read retries are retained where applicable. A real server error can still require retrying.
- Render's existing per-instance rate limiter now gives each authenticated account separate fixed-window budgets: 30 send submissions/minute, 90 chat/thread/unread reads/minute, and 60 mark-read submissions/minute. These are request counts, not delivered message counts. HTTP 429 sends keep the user's draft and do not auto-resend. Counters reset on instance replacement, so this is not distributed or comprehensive abuse protection.
- Static script query versions and visible footer version updated. Existing creator media, verified-signup gate, recovery implementation and database are unchanged.

## Before deployment

```powershell
python manage.py check --settings=config.test_settings
python manage.py makemigrations --check --dry-run --settings=config.test_settings
python manage.py test core.test_launch996 --settings=config.test_settings
python manage.py test core accounts library --settings=config.test_settings
```

Expected 7 new Django tests; 370 total on the unchanged 363-test baseline. Django was unavailable in the patch-author environment; these are unexecuted Django tests, not a verified passing count. Static Python compilation and JavaScript syntax checks passed. Six standalone JavaScript tests passed with Node 22 (`node launch_docs/test_read996.cjs`); Node is optional for the operator and not a runtime dependency.

If production is still on v0.9.9.4, this rollout includes the pending v0.9.9.5 migration accounts.0012_signup995. Confirm a recent private production backup before pushing in that case. If 0012 is already applied, this patch adds no migration. Never commit local databases, secrets or backups. Review the staged filenames. Keep CINESTREAK_PUBLIC_SIGNUP and CINESTREAK_RECOVERY_ENABLED unset or 0. Confirm Render deploys the intended commit and check migration logs.

## Live acceptance checks (not yet performed)

- Use desktop and phone; verify homepage, creator video, login, dashboard, streaks, watchlist, season selection and settings.
- Type a movie name quickly in Discover. Verify the most recent query is shown, no stale results replace it, and a network interruption keeps saved matches where available. Try again on a good connection. Confirm shelves recover after a failed read.
- With two approved accounts, exchange messages, check unread count and mark-as-read. Confirm drafts survive failed sends and no duplicate message is created by automatic retries. Do not flood production to test the rate limits; use the isolated regression tests.
- In browser DevTools Network, record cold first visit and 3 warm visits, same device/network. Record document TTFB and load time; time suggestions and full search separately. Repeat on mobile. Compare with a baseline if available. No measured latency improvement is claimed; client deadlines prevent indefinite waits but do not guarantee fast upstream responses.
- Confirm registration remains closed and recovery disabled; verify account privacy/blocking, logout, support and policy links. Verify TMDB usage and attribution requirements before expansion. Record actual live issues; this is not a penetration test, load test or legal certification.
