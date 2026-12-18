# CineStreak v0.9.9.5 — verified public signup (launch candidate)

Base: 470f4df (v0.9.9.4). This incremental patch is not a public-launch switch.
It introduces an additive accounts.0012_signup995 migration. Existing users, profiles,
messages, recovery records and the creator page are not modified by that migration.
No new packages are required.

## Test locally first

```powershell
python manage.py check --settings=config.test_settings
python manage.py makemigrations --check --dry-run --settings=config.test_settings
python manage.py test accounts.test_signup995 --settings=config.test_settings
python manage.py test core accounts library --settings=config.test_settings
```

Expected: 19 new cases, 363 total, assuming the unchanged baseline of 344.
The release author performed static Python syntax and archive checks, not Django execution.
The tests simulate email delivery. Rehearse the additive migration against the isolated
Neon test branch (not production); verify existing record counts and the migration ledger.
Before production deployment, refresh the production dump if data changed since your
last verified backup. Review staged changes; deploy with registration still closed.

## Signup design

Public signup requests an eight-digit code, valid for 10 minutes and bound to the
requesting browser session. Codes and normalized pending email addresses are keyed
HMACs in PostgreSQL; no account is created until verification and password/rules
validation succeed. A successful signup creates the regular user, profile, and unique
VerifiedRecoveryEmail in one transaction. That verified address enables the existing
recovery flow. Failed delivery invalidates the corresponding challenge. Five incorrect
valid-format attempts lock each code. Requests and sends have shared fixed-window
limits: 120 valid send requests/hour, 3 sends/address/hour, one-minute resend cooldown,
20 signup sends/24 hours, and the existing shared 60 delivery attempts/24 hours.
Verification submissions are limited to 120/hour globally. This intentionally restricts
initial capacity and may deny service during abuse; not a CAPTCHA or comprehensive
bot defense. Expired challenges are purged on later valid send requests once their
expiration is more than one day old; plan scheduled cleanup if traffic stops.

## Render rollout (do not enable signup yet)

Keep CINESTREAK_PUBLIC_SIGNUP unset or 0. No changes to DATABASE_URL or secret key.
When ready, set a public monitored support mailbox (CINESTREAK_SUPPORT_EMAIL), review
privacy/terms, determine retention and moderation procedures, review applicable law and
TMDB developer terms, and configure and test the existing email transport. Public signup
only becomes available when all these settings are present:

- CINESTREAK_PUBLIC_SIGNUP=1
- CINESTREAK_PUBLIC_POLICY_READY=1 (operator confirms actual policy review)
- CINESTREAK_SUPPORT_EMAIL=<monitored public address>
- CINESTREAK_RECOVERY_ENABLED=1
- CINESTREAK_RESEND_KEY and CINESTREAK_MAIL_FROM (real sending-only credentials and approved sender)

Do not copy secrets into source, logs, or chat. The existing recovery config fails startup
if enabled without provider credentials. A missing public-signup prerequisite keeps signup
closed; a malformed support address fails configuration validation. Email availability
is not guaranteed merely by setting these flags. Test delivery to at least two distinct
real recipient addresses, password reset, expiry, spam and abuse controls, both browsers,
existing accounts, privacy controls, support, and moderator workflows before opening.
If the mail provider cannot reach arbitrary users, keep signup closed. If the service is
under attack or delivery fails, set CINESTREAK_PUBLIC_SIGNUP=0 and redeploy; existing users
can still sign in. Keep recovery enabled if possible for existing verified accounts.

## Outstanding launch checks

- Privacy/terms are operational drafts, not legal compliance certification. Decide audience
  age policy, retention/deletion and backup schedule, support and abuse response; review
  relevant jurisdictions before public signup. Public support address is operator-supplied.
- Verify TMDB developer license and official logo/notice: https://developer.themoviedb.org/docs/faq
- Measure live cold/warm latency and mobile flows; check limits for registration, chat,
  reviews, directory and catalogue, and monitor errors. No load or penetration tests run.
- Review database permissions, moderator/admin account protection, logs and restore process.
- Collect controlled beta feedback; public access is not an unlimited-capacity SLA.
