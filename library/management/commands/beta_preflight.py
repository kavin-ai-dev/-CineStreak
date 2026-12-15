import sqlite3
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connections
from django.db.migrations.executor import MigrationExecutor
from django.urls import reverse
from django.contrib.staticfiles import finders
from django.contrib.auth import get_user_model
from config.limits94 import consume


class Command(BaseCommand):
    help = 'Check the actual private-beta configuration; does not deploy or open registration.'

    def handle(self, *args, **options):
        if settings.DEBUG or settings.SETTINGS_MODULE != 'config.production':
            raise CommandError('Run with --settings=config.production and configured production secrets.')
        if settings.CINESTREAK_OPEN_REGISTRATION or not settings.SECURE_SSL_REDIRECT:
            raise CommandError('Private beta must use HTTPS and closed registration.')
        for name in ('django.middleware.security.SecurityMiddleware','django.middleware.csrf.CsrfViewMiddleware','django.contrib.auth.middleware.AuthenticationMiddleware','config.limits94.BetaLimits'):
            if name not in settings.MIDDLEWARE:
                raise CommandError('Missing middleware: '+name)
        if not settings.SESSION_COOKIE_SECURE or not settings.CSRF_COOKIE_SECURE:
            raise CommandError('Secure cookies required.')
        if not Path(settings.PRIVATE_STORAGE).is_dir():
            raise CommandError('Create the private writable cache directory first.')
        db = Path(settings.DATABASES['default']['NAME'])
        if not db.is_file():
            raise CommandError('Production database not initialized. Run migrate first.')
        executor = MigrationExecutor(connections['default'])
        if executor.migration_plan(executor.loader.graph.leaf_nodes()):
            raise CommandError('Pending database migrations.')
        for name in ('admin:login','accounts:login','accounts:dashboard','library:rank_finder','library:credits'):
            reverse(name)
        for asset in ('core/style.css','library/rank93.js','library/rank93.css'):
            if not finders.find(asset) or not (Path(settings.STATIC_ROOT)/asset).is_file():
                raise CommandError('Missing collected static asset: '+asset)
        if not get_user_model().objects.filter(is_superuser=True,is_active=True).exists():
            raise CommandError('Create an active production administrator first.')
        try:
            import secrets
            consume(settings.CINESTREAK_LIMIT_DB, settings.SECRET_KEY, 'preflight', secrets.token_hex(16), 1, 60)
        except (OSError, ValueError, sqlite3.Error) as exc:
            raise CommandError('Rate-limit database is not writable.') from exc
        self.stdout.write(self.style.SUCCESS('Local production checks passed. External HTTPS, abuse testing, backup restore and license review still required.'))
