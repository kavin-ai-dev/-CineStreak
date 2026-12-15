# CineStreak — codebase orientation (v0.9.4)

This is a map of the released modules, not a claim that the entire live project
has been audited. The original settings and generated scaffold are local.

| Layer | Main files and responsibilities |
|---|---|
| Django configuration | config/settings.py (local), config/urls.py, config/production.py (opt-in beta), config/limits94.py |
| Landing page | core/views.py, core/templates/core/, core/static/core/ |
| Accounts and profile | accounts/views.py, forms.py, models.py, watching92.py |
| Community & friends | accounts/community56.py, network57.py, social.py, safety90.py |
| Chat and shared viewing | accounts/chat70.py, watch71.py |
| Library | library/views.py, models.py, reviews.py, identity.py |
| TMDB integration | library/tmdb.py, local55.py, recovery72.py, release63.py |
| Discovery and recommendation | discovery54.py, related.py, explore60.py, pulse61.py |
| Guides | guides80.py, guide_data80.py, guide_data82.py, watchorder81.py, watchorder81_data.py |
| Episode and ranking intelligence | intelligence92.py, rank93.py, management/commands/refresh_rankings.py |
| Front end | Django templates, CSS and browser JS under each app's static directory |

Request flow: browser -> Django URL dispatcher -> view -> database/cache or
server-side TMDB request -> template or JSON -> browser. The TMDB token remains
server-side. SQLite contains accounts, entries, episode logs, reviews and social
state; catalogue cache and ranking snapshots are separate local files.

Suggested learning order after beta: Python and HTTP/JSON; Django routing,
templates and forms; models, migrations and ORM; authentication/CSRF and privacy;
TMDB caching, failures and retries; charts, recommendations and search; JS and
responsive UI; tests, deployment and backups. Reproduce a feature yourself and
explain its limitations before describing it in interviews.
