"""Run owner commands on a separate exported project, never the laptop DB."""
import argparse
import getpass
import os
import secrets
import shutil


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['createsuperuser','refresh_rankings','check'])
    p.add_argument('--limit',type=int,choices=[250,500,1000,5000,10000],default=250)
    args = p.parse_args()
    if not __import__('sys').stdin.isatty():
        p.error('Use an interactive terminal for hidden credential entry.')
    print('These commands target the Neon beta database, NOT your local CineStreak database.')
    os.environ['DATABASE_URL'] = getpass.getpass('Neon connection URL (hidden): ').strip()
    os.environ['TMDB_READ_TOKEN'] = getpass.getpass('TMDB read token (hidden): ').strip() if args.action=='refresh_rankings' else 'owner-command-no-api-access'
    os.environ['RENDER_EXTERNAL_HOSTNAME'] = input('Assigned Render hostname, without https://: ').strip()
    # A command-local secret does not change the server signing secret or sessions.
    os.environ['CINESTREAK_SECRET_KEY'] = secrets.token_urlsafe(64)
    os.environ['CINESTREAK_OWNER_COMMAND'] = '1'
    os.environ['DJANGO_SETTINGS_MODULE'] = 'config.render97'
    import django
    django.setup()
    from django.conf import settings
    from django.core.management import call_command
    try:
        if args.action == 'refresh_rankings': call_command(args.action,limit=args.limit)
        elif args.action == 'check': call_command('check',deploy=True)
        else: call_command('createsuperuser',interactive=True)
    finally:
        shutil.rmtree(settings.PRIVATE_STORAGE,ignore_errors=True)

if __name__ == '__main__': main()
