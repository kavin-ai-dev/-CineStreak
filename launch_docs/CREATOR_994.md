# CineStreak — cinematic creator page candidate for v0.9.9.4

This overlay supersedes the earlier creator-only ZIP. Apply it on the clean `acd9af5` v0.9.9.3 commit, or on the earlier creator patch if no conflicting edits were made. It adds the public read-only `/about/creator/` page and links from Settings, home/account footers and the TMDB credits page. The existing version label remains v0.9.9.3 pending the full v0.9.9.4 release. No settings, models, migrations, dependencies, secrets or authentication rules are changed.

The bundled portrait is the supplied photo, re-encoded without EXIF metadata. The six-second 720×960 H.264 MP4 is a silent camera push-in made from that same still image, not footage of the creator moving. It is served locally on the creator page only; there is no external video provider. Text appears with a short CSS reveal. The video plays once automatically where supported, except with reduced motion or data-saving preference, or in an initially hidden tab. Play/pause/replay are available; the image remains visible if video fails or JavaScript is off. If the photo is absent the KP monogram remains. The portrait and film are public assets; only a maintainer can edit them in source. Removing them later does not erase historical Git copies or visitors' saved copies.

## Test locally before committing

```powershell
python manage.py check --settings=config.test_settings
python manage.py makemigrations --check --dry-run --settings=config.test_settings
python manage.py test core.test_creator994 --settings=config.test_settings
python manage.py test core accounts library --settings=config.test_settings
```

Nine creator tests; expected 344 total against the confirmed 335 baseline. Python compilation, JavaScript syntax, MP4 metadata and standalone Chromium preview checks passed in the authoring environment. The standalone preview is not the full Django page: Django was unavailable and a local HTTP browser preview was blocked, so browser checks used embedded local assets. Test the real page locally at `/about/creator/`, both signed in and out, dark/light themes, desktop and mobile; verify video starts, pause/replay, fallback and links. Verify production static collection and video playback after deployment. Keep registration and email delivery settings unchanged. Deploy and verify v0.9.9.3 first if it is not already live. This is not the final security audit.
