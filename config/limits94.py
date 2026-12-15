"""Single-host, cross-worker fixed-window counters for a small private beta."""
import hashlib
import hmac
import ipaddress
import sqlite3
import time
from contextlib import closing


def address(remote, forwarded=None, trust=False):
    # Never accept arbitrary X-Forwarded-For lists or untrusted headers.
    return ipaddress.ip_address(forwarded if trust else remote).compressed


def consume(db, secret, bucket, identity, limit, seconds, now=None):
    now = int(time.time() if now is None else now)
    expires = (now // seconds + 1) * seconds
    key = hmac.new(secret.encode(), (bucket+'\0'+identity).encode(), hashlib.sha256).hexdigest()
    with closing(sqlite3.connect(db, timeout=2, isolation_level=None)) as conn:
        conn.execute('CREATE TABLE IF NOT EXISTS limits (key TEXT PRIMARY KEY, expires INTEGER NOT NULL, hits INTEGER NOT NULL)')
        conn.execute('CREATE INDEX IF NOT EXISTS limits_expiry ON limits(expires)')
        conn.execute('BEGIN IMMEDIATE')
        try:
            conn.execute('DELETE FROM limits WHERE expires <= ?', (now,))
            row = conn.execute('SELECT hits FROM limits WHERE key=?', (key,)).fetchone()
            hits = row[0] if row else 0
            allowed = hits < limit
            if allowed:
                conn.execute('INSERT INTO limits VALUES (?,?,1) ON CONFLICT(key) DO UPDATE SET hits=hits+1', (key,expires))
            conn.execute('COMMIT')
        except Exception:
            conn.execute('ROLLBACK')
            raise
    return allowed, max(1, expires-now)


class BetaLimits:
    """Production only. CSRF middleware runs before this process_view hook."""
    CATALOGUE = frozenset({'suggestions','guide_suggestions','rank_catalogue_search','shelves','daily_feed','daily_edition','related','detail','person','explore','watch_order','compare92','global92','premiere','discover','home_art','profile_art'})

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_view(self, request, view_func, view_args, view_kwargs):
        from django.conf import settings
        from django.http import HttpResponse
        from django.utils.cache import add_never_cache_headers
        match = request.resolver_match
        if not match:
            return None
        if request.method == 'POST' and (match.view_name == 'accounts:login' or (match.namespace == 'admin' and match.url_name == 'login')):
            bucket, limit, seconds = 'login', 12, 300
        elif request.method in ('GET','HEAD') and match.namespace == 'library' and match.url_name in self.CATALOGUE:
            bucket, limit, seconds = 'catalogue', 180, 60
        else:
            return None
        try:
            identity = address(request.META.get('REMOTE_ADDR',''), request.META.get('HTTP_X_CINESTREAK_CLIENT_IP',''), settings.CINESTREAK_TRUST_CLIENT_IP_PROXY)
            allowed, retry = consume(settings.CINESTREAK_LIMIT_DB, settings.SECRET_KEY, bucket, identity, limit, seconds)
        except (ValueError, OSError, sqlite3.Error):
            # Fail closed; do not expose paths or internal errors.
            response = HttpResponse('Service temporarily unavailable. Please try again shortly.', status=503)
            response['Retry-After'] = '5'
        else:
            if allowed:
                return None
            response = HttpResponse('Too many requests. Please try again shortly.', status=429)
            response['Retry-After'] = str(retry)
        add_never_cache_headers(response)
        return response
