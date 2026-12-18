"""Opt-in email delivery. Never log message contents, recipient or API key."""
import json
import logging
import ssl
from urllib.request import Request, build_opener, HTTPSHandler, HTTPRedirectHandler
from django.conf import settings
from django.core.mail import send_mail

logger = logging.getLogger(__name__)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def enabled():
    return getattr(settings, 'CINESTREAK_RECOVERY_ENABLED', False) and (
        getattr(settings, 'CINESTREAK_RECOVERY_TRANSPORT', '') == 'django' or
        (getattr(settings, 'CINESTREAK_RECOVERY_TRANSPORT', '') == 'resend' and
         bool(getattr(settings, 'CINESTREAK_RESEND_KEY', '') and getattr(settings, 'CINESTREAK_MAIL_FROM', ''))))


def deliver(email, code, purpose):
    subject = 'CineStreak email verification' if purpose in ('link','signup') else 'CineStreak password recovery'
    body = f'Your CineStreak code is {code}. It expires in 10 minutes. Use it only in the browser where you requested it. Never share this code. If you did not request it, ignore this email.'
    try:
        if not enabled():
            return False
        if settings.CINESTREAK_RECOVERY_TRANSPORT == 'django':
            return send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [email], fail_silently=False) == 1
        payload = json.dumps({'from':settings.CINESTREAK_MAIL_FROM, 'to':[email], 'subject':subject, 'text':body}).encode()
        req = Request('https://api.resend.com/emails', data=payload, headers={
            'Authorization':'Bearer '+settings.CINESTREAK_RESEND_KEY, 'Content-Type':'application/json',
            'User-Agent':'CineStreak/0.9.9.3'}, method='POST')
        opener = build_opener(HTTPSHandler(context=ssl.create_default_context()), NoRedirect())
        with opener.open(req, timeout=8) as response:
            return 200 <= response.status < 300
    except Exception:
        # Provider exceptions may contain addresses or credentials. Never echo them.
        logger.warning('CineStreak recovery email delivery failed.')
        return False
