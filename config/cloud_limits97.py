"""Single-instance private beta throttle; proxy-wide login guard plus account buckets."""
import sqlite3
from .limits94 import BetaLimits, consume, address

class CloudLimits(BetaLimits):
    def process_view(self, request, view_func, view_args, view_kwargs):
        from django.conf import settings
        from django.http import HttpResponse
        from django.utils.cache import add_never_cache_headers
        match = request.resolver_match
        if not match:
            return None
        login = request.method == 'POST' and (match.view_name == 'accounts:login' or (match.namespace == 'admin' and match.url_name == 'login'))
        catalogue = request.method in ('GET','HEAD') and match.namespace == 'library' and match.url_name in self.CATALOGUE
        sensitive = request.method == 'POST' and request.user.is_authenticated and match.view_name in ('accounts:password992', 'accounts:delete992', 'accounts:email993', 'accounts:codes997')
        chat = None
        if request.user.is_authenticated:
            if match.view_name == 'accounts:chat_thread':
                if request.method == 'POST':
                    chat = ('chat-send', 30, 60)
                elif request.method == 'GET':
                    chat = ('chat-read', 90, 60)
            elif match.view_name == 'accounts:unread993' and request.method == 'GET':
                chat = ('chat-read', 90, 60)
            elif match.view_name == 'accounts:read993' and request.method == 'POST':
                chat = ('chat-mark', 60, 60)
        if not (login or catalogue or sensitive or chat):
            return None
        try:
            remote = address(request.META.get('REMOTE_ADDR',''))
            if login:
                # A proxy can serve many users; do not use unverified forwarding headers.
                username = request.POST.get('username','').strip().casefold()[:150]
                checks = [('login-proxy',remote,60,300),('login-name',username,12,300)]
            elif sensitive:
                checks = [('account-security', 'user:'+str(request.user.pk), 8, 300)]
            elif chat:
                bucket, maximum, seconds = chat
                checks = [(bucket, 'user:'+str(request.user.pk), maximum, seconds)]
            else:
                identity = 'user:'+str(request.user.pk) if request.user.is_authenticated else 'proxy:'+remote
                checks = [('catalogue',identity,180,60)]
            for bucket, identity, maximum, seconds in checks:
                allowed, retry = consume(settings.CINESTREAK_LIMIT_DB,settings.SECRET_KEY,bucket,identity,maximum,seconds)
                if not allowed:
                    response = HttpResponse('Too many requests. Please try again shortly.',status=429)
                    response['Retry-After'] = str(retry)
                    break
            else:
                return None
        except (ValueError,OSError,sqlite3.Error):
            response = HttpResponse('Service temporarily unavailable. Please try again shortly.',status=503)
            response['Retry-After'] = '5'
        add_never_cache_headers(response)
        return response
