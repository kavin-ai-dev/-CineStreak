# CineStreak v0.9.9.8 — first beta feedback

Patch only. Baseline reconstructed from v0.9.9.2 and the subsequent shipped updates through v0.9.9.7 (cinematic v0.9.9.4). Apply only to a clean v0.9.9.7 working tree. Save your work first. No new dependencies, settings, migration or data rewrite.

- Signed-in home shows the requesting user's actual current and longest streak, recent saved titles, and quick links, without calling TMDB. Guest home keeps the clearly labelled interactive demo.
- Streak instructions reuse existing activity logic (India time, completed titles and episode records; no login credit). No rule changes.
- Consistent five main tabs on authenticated pages, accessible browser history controls, alerts and message shortcut preserved. Discover categories and Settings remain available.
- Existing six-step guide explains navigation and logging; replay via Home or Settings. Auto-open does not obscure initial recovery codes.
- Optional client-side plaintext recovery-code download, plus a warning to store it securely and delete unprotected copies. The code page remains no-store. Password and recovery-code verification, signup, throttling and CAPTCHA are unchanged. Lost password plus lost codes remains an unresolved limitation. Do not reset accounts without proof of ownership.
- CSS-only hover and entry polish; honors system and app reduced-motion preference. No new animation library.

## Required pre-deploy checks

From the activated project virtual environment:

```
python manage.py check --settings=config.test_settings
python manage.py makemigrations --check --dry-run --settings=config.test_settings
python manage.py test core.test_feedback998 --settings=config.test_settings
python manage.py test core accounts library --settings=config.test_settings
```

Eight new Django tests; expected total 393 if baseline is unchanged. Django unavailable in the patch-generation environment; runtime suite not executed there. Python syntax, JS syntax, streak pure-function sanity checks, archive integrity checked. Do not deploy until local tests pass. Review git diff, especially if local code has diverged.

Manual smoke: as a guest confirm sample labeling; as a new user confirm zero real streak and no demo; as an existing user compare homepage with profile. Test phone and desktop navigation, settings, messages, alerts, watchlist, PWA, onboarding, light/dark and reduced motion. Test a disposable user's recovery-code download in a private environment; delete the plaintext test file after checking. Verify a valid recovery reset still succeeds and old codes are rejected. No production secrets should be shared.

No production deploy performed. Refresh backup if needed, keep previous release commit available, and use Render's rollback/redeploy if necessary. Keep existing environment variables unchanged.
