"""Expose the same registration policy used by the registration view."""
from django.conf import settings


def registration_context(request):
    opened = getattr(settings, 'CINESTREAK_OPEN_REGISTRATION', True)
    if getattr(settings, 'CINESTREAK_CODE_SIGNUP', False):
        from .codes997 import available
        opened = available()
    elif getattr(settings, 'CINESTREAK_REQUIRE_VERIFIED_SIGNUP', False):
        from .signup995 import available
        opened = available()
    return {'registration_open': opened, 'public_support_email': getattr(settings, 'CINESTREAK_SUPPORT_EMAIL', '')}
