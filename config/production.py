"""Opt-in production configuration. Keep local config.settings unchanged."""
from .settings import *  # noqa
import os
from pathlib import Path
from django.core.exceptions import ImproperlyConfigured

def required(name):
    value=os.environ.get(name,'').strip()
    if not value: raise ImproperlyConfigured(name+' must be set for production.')
    return value

DEBUG=False
SECRET_KEY=required('CINESTREAK_SECRET_KEY')
if len(SECRET_KEY)<50 or len(set(SECRET_KEY))<5 or SECRET_KEY.startswith('django-insecure-'):
    raise ImproperlyConfigured('Provide a strong, unique production secret.')
SECRET_KEY_FALLBACKS=[]
ALLOWED_HOSTS=[h.strip() for h in required('CINESTREAK_ALLOWED_HOSTS').split(',') if h.strip()]
if not ALLOWED_HOSTS or any('*' in h or h.startswith('.') or '/' in h or '://' in h for h in ALLOWED_HOSTS):
    raise ImproperlyConfigured('Set explicit hostnames only.')
CSRF_TRUSTED_ORIGINS=['https://'+h for h in ALLOWED_HOSTS]
SECURE_SSL_REDIRECT=True
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True
SESSION_COOKIE_HTTPONLY=True
SESSION_COOKIE_SAMESITE='Lax'
CSRF_COOKIE_SAMESITE='Lax'
SECURE_HSTS_SECONDS=3600  # raise after verifying HTTPS
SECURE_HSTS_INCLUDE_SUBDOMAINS=False
SECURE_HSTS_PRELOAD=False
SECURE_CONTENT_TYPE_NOSNIFF=True
SECURE_REFERRER_POLICY='same-origin'
X_FRAME_OPTIONS='DENY'
# Enable ONLY behind a trusted proxy which strips client-supplied forwarded headers.
SECURE_PROXY_SSL_HEADER=('HTTP_X_FORWARDED_PROTO','https') if os.environ.get('CINESTREAK_TRUST_HTTPS_PROXY')=='1' else None
USE_X_FORWARDED_HOST=False
CINESTREAK_OPEN_REGISTRATION=False
CINESTREAK_ENV_TOKEN_ONLY=True
required('TMDB_READ_TOKEN')
# A new private-beta database on durable storage, separate from the developer DB.
DATABASES={'default':{'ENGINE':'django.db.backends.sqlite3','NAME':Path(required('CINESTREAK_DB_PATH')).expanduser().resolve(),'OPTIONS':{'timeout':10}}}
if DATABASES['default']['NAME'] == (Path(BASE_DIR)/'db.sqlite3').resolve():
    raise ImproperlyConfigured('Use a separate production database, not the development database.')
AUTH_PASSWORD_VALIDATORS=[{'NAME':'django.contrib.auth.password_validation.'+name} for name in ('UserAttributeSimilarityValidator','MinimumLengthValidator','CommonPasswordValidator','NumericPasswordValidator')]
STATIC_URL='/static/'
STATIC_ROOT=Path(BASE_DIR)/'staticfiles'
# Never place database, backups or developer files under this public directory.
if DATABASES['default']['NAME'].is_relative_to(STATIC_ROOT.resolve()):
    raise ImproperlyConfigured('Database must be outside STATIC_ROOT.')

# v0.9.4: single-host beta storage, request limits, and safe defaults.
_private_raw = Path(required('CINESTREAK_LOCAL_DIR')).expanduser()
if not _private_raw.is_absolute():
    raise ImproperlyConfigured('CINESTREAK_LOCAL_DIR must be absolute.')
PRIVATE_STORAGE = _private_raw.resolve()
_db_raw = Path(required('CINESTREAK_DB_PATH')).expanduser()
if not _db_raw.is_absolute():
    raise ImproperlyConfigured('CINESTREAK_DB_PATH must be absolute.')
# Avoid publishing the private database, caches or uploaded content via static.
_public_roots = [STATIC_ROOT.resolve()]
if globals().get('MEDIA_ROOT'):
    _public_roots.append(Path(MEDIA_ROOT).resolve())
for private in (PRIVATE_STORAGE, DATABASES['default']['NAME']):
    if any(private.is_relative_to(public) or public.is_relative_to(private) for public in _public_roots):
        raise ImproperlyConfigured('Private storage must be separate from served static/media directories.')
CINESTREAK_LIMIT_DB = PRIVATE_STORAGE/'beta-limits94.sqlite3'
if DATABASES['default']['NAME'] in (CINESTREAK_LIMIT_DB, PRIVATE_STORAGE/'public-cache-v55.sqlite3'):
    raise ImproperlyConfigured('Application database must not overlap the cache or rate-limit database.')
CINESTREAK_TRUST_CLIENT_IP_PROXY = os.environ.get('CINESTREAK_TRUST_CLIENT_IP_PROXY') == '1'
if CINESTREAK_TRUST_CLIENT_IP_PROXY and not SECURE_PROXY_SSL_HEADER:
    raise ImproperlyConfigured('Client IP proxy trust requires the explicitly trusted HTTPS proxy configuration.')
MIDDLEWARE = [*MIDDLEWARE, 'config.limits94.BetaLimits']
SESSION_ENGINE = 'django.contrib.sessions.backends.db'
SESSION_COOKIE_NAME = 'cinestreak_beta_session'
CSRF_COOKIE_NAME = 'cinestreak_beta_csrf'
DATA_UPLOAD_MAX_MEMORY_SIZE = 2_621_440
# Do not log request bodies or headers. Host log configuration is separate.
LOGGING = {'version':1,'disable_existing_loggers':False,
           'handlers':{'console':{'class':'logging.StreamHandler','level':'WARNING'}},
           'root':{'handlers':['console'],'level':'WARNING'}}
