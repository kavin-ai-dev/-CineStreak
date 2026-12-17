"""Expose the same registration policy used by the registration view."""
from django.conf import settings


def registration_context(request):
    return {'registration_open': getattr(settings, 'CINESTREAK_OPEN_REGISTRATION', True)}
