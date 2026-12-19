"""Render-only private beta. No dependence on local development settings or DB."""
from .settings import *
from .neon97 import database_config
from django.core.exceptions import ImproperlyConfigured
import certifi
import os
import re
import tempfile


def required(name):
    value = os.environ.get(name, '').strip()
    if not value:
        raise ImproperlyConfigured(name + ' is required.')
    return value

DEBUG = False
SECRET_KEY = required('CINESTREAK_SECRET_KEY')
if len(SECRET_KEY) < 50 or len(set(SECRET_KEY)) < 8:
    raise ImproperlyConfigured('Set a unique strong CINESTREAK_SECRET_KEY.')
SECRET_KEY_FALLBACKS = []
host = os.environ.get('RENDER_EXTERNAL_HOSTNAME','').strip().lower()
if not re.fullmatch(r'[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.onrender\.com', host):
    raise ImproperlyConfigured('RENDER_EXTERNAL_HOSTNAME must be the assigned onrender.com hostname.')
ALLOWED_HOSTS = [host]
CSRF_TRUSTED_ORIGINS = ['https://' + host]
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO','https')
USE_X_FORWARDED_HOST = False
SECURE_SSL_REDIRECT = True
SECURE_REDIRECT_EXEMPT = [r'^healthz/$']  # platform probe only, no account or DB data
SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = CSRF_COOKIE_SAMESITE = 'Lax'
SECURE_HSTS_SECONDS = 3600
SECURE_HSTS_INCLUDE_SUBDOMAINS = SECURE_HSTS_PRELOAD = False
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = 'same-origin'
X_FRAME_OPTIONS = 'DENY'
CINESTREAK_OPEN_REGISTRATION = False
CINESTREAK_ENV_TOKEN_ONLY = True
required('TMDB_READ_TOKEN')
try:
    DATABASES = {'default':database_config(required('DATABASE_URL'))}
except ValueError as exc:
    raise ImproperlyConfigured(str(exc)) from None
DATABASES['default']['OPTIONS']['sslrootcert'] = certifi.where()
CINESTREAK_DATABASE_RANKINGS = True
# Only disposable public API cache and counters here; Render can erase this directory.
PRIVATE_STORAGE = Path(tempfile.mkdtemp(prefix='cinestreak97-')) if os.environ.get('CINESTREAK_OWNER_COMMAND') == '1' else Path(tempfile.gettempdir())/'cinestreak97-runtime'
PRIVATE_STORAGE.mkdir(mode=0o700,parents=True,exist_ok=True)
os.environ['CINESTREAK_LOCAL_DIR'] = str(PRIVATE_STORAGE)
CINESTREAK_LIMIT_DB = PRIVATE_STORAGE/'beta-limits94.sqlite3'
# Never trust user-provided forwarded client addresses for throttling.
CINESTREAK_TRUST_CLIENT_IP_PROXY = False
MIDDLEWARE = [*MIDDLEWARE]
MIDDLEWARE.insert(1,'whitenoise.middleware.WhiteNoiseMiddleware')
MIDDLEWARE.append('config.cloud_limits97.CloudLimits')
STATIC_ROOT = BASE_DIR/'staticfiles'
STORAGES = {'default':{'BACKEND':'django.core.files.storage.FileSystemStorage'},'staticfiles':{'BACKEND':'whitenoise.storage.CompressedStaticFilesStorage'}}
SESSION_ENGINE = 'django.contrib.sessions.backends.db'
SESSION_COOKIE_NAME = 'cinestreak_beta_session'
CSRF_COOKIE_NAME = 'cinestreak_beta_csrf'
DATA_UPLOAD_MAX_MEMORY_SIZE = 2_621_440
FILE_UPLOAD_MAX_MEMORY_SIZE = 2_621_440
CACHES = {'default':{'BACKEND':'django.core.cache.backends.locmem.LocMemCache','LOCATION':'cinestreak-render97','OPTIONS':{'MAX_ENTRIES':256}}}
LOGGING = {'version':1,'disable_existing_loggers':False,'handlers':{'console':{'class':'logging.StreamHandler','level':'WARNING'}},'root':{'handlers':['console'],'level':'WARNING'}}

# Opt-in HTTPS email delivery. No SMTP or new dependency on Render.
CINESTREAK_RECOVERY_ENABLED = os.environ.get('CINESTREAK_RECOVERY_ENABLED') == '1'
CINESTREAK_RECOVERY_TRANSPORT = 'resend'
CINESTREAK_RESEND_KEY = os.environ.get('CINESTREAK_RESEND_KEY','').strip()
CINESTREAK_MAIL_FROM = os.environ.get('CINESTREAK_MAIL_FROM','').strip()
if CINESTREAK_RECOVERY_ENABLED and not (CINESTREAK_RESEND_KEY and CINESTREAK_MAIL_FROM):
    raise ImproperlyConfigured('Email recovery requires CINESTREAK_RESEND_KEY and CINESTREAK_MAIL_FROM.')

# Public signup is deliberately opt-in and always requires verified email.
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
CINESTREAK_REQUIRE_VERIFIED_SIGNUP = True
CINESTREAK_SUPPORT_EMAIL = os.environ.get('CINESTREAK_SUPPORT_EMAIL','').strip()
if CINESTREAK_SUPPORT_EMAIL:
    try:
        validate_email(CINESTREAK_SUPPORT_EMAIL)
    except ValidationError:
        raise ImproperlyConfigured('Set a valid public support email.') from None
# Missing launch prerequisites keep registration closed rather than taking the site down.
CINESTREAK_OPEN_REGISTRATION = bool(os.environ.get('CINESTREAK_PUBLIC_SIGNUP') == '1'
    and CINESTREAK_RECOVERY_ENABLED and CINESTREAK_SUPPORT_EMAIL
    and os.environ.get('CINESTREAK_PUBLIC_POLICY_READY') == '1')

# Alternative public beta: no email dependency, but require real Turnstile keys and policy readiness.
CINESTREAK_CODE_SIGNUP = os.environ.get('CINESTREAK_CODE_SIGNUP') == '1'
CINESTREAK_TURNSTILE_SITEKEY = os.environ.get('CINESTREAK_TURNSTILE_SITEKEY', '').strip()
CINESTREAK_TURNSTILE_SECRET = os.environ.get('CINESTREAK_TURNSTILE_SECRET', '').strip()
CINESTREAK_TURNSTILE_HOSTNAME = host
if CINESTREAK_CODE_SIGNUP:
    # Cloudflare dummy keys must never open production signup.
    real_keys = (CINESTREAK_TURNSTILE_SITEKEY and CINESTREAK_TURNSTILE_SECRET
        and not re.match(r'^[123]x0{10,}', CINESTREAK_TURNSTILE_SITEKEY)
        and not re.match(r'^[123]x0{10,}', CINESTREAK_TURNSTILE_SECRET))
    CINESTREAK_OPEN_REGISTRATION = bool(os.environ.get('CINESTREAK_PUBLIC_SIGNUP') == '1'
        and os.environ.get('CINESTREAK_PUBLIC_POLICY_READY') == '1'
        and CINESTREAK_SUPPORT_EMAIL and real_keys)
