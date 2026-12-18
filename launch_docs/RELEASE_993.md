# CineStreak v0.9.9.3 — private beta update candidate

Base: `9480a8b55394d7cb7af6ee897c75a8fdbef7d728`. Overlay only: apply to the clean `D:\CineStreak_Cloud` repository, not the original laptop project. No requirements changes, secrets, databases, or Git metadata are included. Public signup remains closed on Render.

## Release gate (before push)

```powershell
cd D:\CineStreak_Cloud
python manage.py check --settings=config.test_settings
python manage.py makemigrations --check --dry-run --settings=config.test_settings
python manage.py test accounts.test_recovery993 --settings=config.test_settings
python manage.py test core accounts library --settings=config.test_settings
python -m pip check
```

Expected: 21 new tests, 335 total if the supplied baseline's 314 still pass. This is an expectation, not a verified result. Python and the new JavaScript passed syntax checks in the authoring environment; Django dependencies could not be installed there. Stop if any test or migration check fails. The tests use in-memory SQLite and fake email delivery, not live PostgreSQL or external mail. Do not use test_settings on Render. Review the source and browser behavior before release.

## Migration and backup gate

`accounts.0011_recovery993` adds verified address, challenge and rate-limit tables and a read flag to cinema messages. It does not trust or copy the existing User.email field. Existing messages start read; new messages start unread. Render startup already calls migrate. No manual creation of a migration is needed if the dry-run reports no changes.

Before deploying, back up the existing Neon database and verify restoration to a separate disposable branch/database. Use the existing RENDER_SETUP.md backup guidance, a PostgreSQL client compatible with the server, a direct (non-pooled) endpoint, TLS certificate verification, and a password prompt or secure passfile. Do not include a connection URL or password in commands, chat, Git, or screenshots. Store the custom-format dump outside the repository on encrypted private storage. Inspect it with `pg_restore --list <dump>` (not proof of restore), then restore to the separate empty target with `pg_restore --exit-on-error --no-owner --no-privileges` plus the explicit test database connection options and dump path. Verify the destination is not production before running restore. Compare counts of users, messages, watch history and migration records; test the new migration against the restored database. Use a disposable test account for functional checks. Never publish the backup, never restore into the live database for testing, and remove the test branch/dump according to your retention policy and free-tier limits. No production backup, restore or migration has been performed by the author of this update.

## Enable email only after the private-beta deployment and provider setup

The code is disabled by default. First deploy with `CINESTREAK_RECOVERY_ENABLED` absent or `0`; confirm the migration, normal login, settings and messaging work. Render Free blocks SMTP ports 25, 465 and 587, so this release uses the Resend HTTPS API. No additional pip dependencies are required. Use a sending-only API key. Configure these in Render Environment, not source files:

- `CINESTREAK_RECOVERY_ENABLED=1`
- `CINESTREAK_RESEND_KEY` = your sending-only key (secret)
- `CINESTREAK_MAIL_FROM` = sender authorized by your provider, e.g. `CineStreak <security@YOUR_VERIFIED_DOMAIN>`

Resend's `onboarding@resend.dev` test sender can send to your own Resend account address only. Arbitrary beta recipients require a verified sending domain; this may cost money if you do not already own one. Do not purchase a domain or add payment information just to test this release. You can keep recovery off or test a disposable user with your own provider-account email. Never post the actual API key. No production email was sent in development of this candidate. Check your provider quota/terms independently. The app caps send attempts at 60 per rolling 24-hour fixed window across the beta; per account and purpose, 60-second resend cooldown, five sends per one-hour window, eight-digit codes, ten-minute expiry, five incorrect code attempts. The global request limits (240 link / 360 reset POSTs per hour) and existing account-security middleware are intentionally small-beta limits, not a public abuse-prevention system. All challenge state is DB-backed; the existing Render middleware counters are ephemeral. Recovery responses avoid directly revealing whether an email is registered; synchronous provider calls can still reveal timing differences. Public launch requires a review of timing enumeration, distributed abuse protection, email provider retention, account takeover and concurrency tests, and a proper support process. Administrators use the established separate manual recovery route. Codes are HMAC-protected at rest, bound to the requesting browser session and password hash, and invalidated after use or email replacement. No codes or key are printed by the app. Provider-side storage is a separate concern; review provider settings.

Official references: https://render.com/docs/outbound-connections ; https://resend.com/docs/api-reference/emails/send-email ; https://resend.com/docs/knowledge-base/403-error-resend-dev-domain

## Live acceptance (two ordinary disposable users)

1. Check existing account login, password change, streaks, profile and chat. Signup must remain closed.
2. With mail disabled, recovery must show the manual support fallback.
3. With configured test delivery, open Settings > Verified recovery email. Wrong current password must not send. Correct password sends a code; confirm the address is not linked until code verification. Test wrong/expired code and replay. Verify the address.
4. Sign out, use Forgot your password, request a code, reset the password, then sign in using the new password. Check the old password and previously authenticated sessions no longer work. Unverified accounts and staff/superusers cannot use automatic recovery.
5. From a second ordinary user, send a chat message. The recipient's floating Messages shortcut updates on the next visible-page poll (normally 30 seconds); inbox shows unread count. Opening the thread marks the displayed batch as read via a CSRF-protected POST. The manual button remains available. Sender's own messages do not count. Blocked/removed connections must not appear. No OS push, background alerts, or email chat notifications are included.
6. Test on mobile and desktop, redeploy and ensure data survives. Confirm backup/restore and PostgreSQL gates before approving further releases.

Keep the public beta closed. v0.9.9.4 is the final security, privacy, recovery, backup, performance and production-readiness milestone, not a claim of security certification.
