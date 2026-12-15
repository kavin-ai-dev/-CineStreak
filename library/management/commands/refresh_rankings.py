from django.core.management.base import BaseCommand, CommandError
from library.rank93 import build_snapshot, save_snapshot
from library.tmdb import TMDBError

class Command(BaseCommand):
    help='Build local public TMDB-based chart snapshots (up to 10,000 eligible titles per format).'
    def add_arguments(self, parser):
        parser.add_argument('--limit',type=int,choices=[250,500,1000,5000,10000],default=1000,help='Requested titles per format; actual eligible count may be lower.')
        parser.add_argument('--kind',choices=['movie','tv','all'],default='all')
    def handle(self,*args,**options):
        kinds=('movie','tv') if options['kind']=='all' else (options['kind'],)
        for kind in kinds:
            self.stdout.write('Collecting '+kind+' rankings…')
            try:
                data=build_snapshot(kind,limit=options['limit']); save_snapshot(data)
            except (TMDBError,OSError) as exc:
                raise CommandError('Chart refresh stopped; any earlier saved chart remains available. '+str(exc)) from None
            self.stdout.write(self.style.SUCCESS(f"{kind}: {len(data['rows'])} ranked titles, {data['pages']} pages."))
