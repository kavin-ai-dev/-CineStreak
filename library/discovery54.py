from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.http import Http404
from django.views.decorators.http import require_GET
from django.views.decorators.cache import never_cache
from .identity import chart_rows,MIN_VOTES,PRIOR_WEIGHT
from .related import recommendations
from .views import valid_title
from . import tmdb
from .recovery72 import mark_retry
from .models import TitleMetadata
import logging

logger = logging.getLogger(__name__)

@login_required(login_url='accounts:login')
@require_GET
@never_cache
def charts(request):
    kind=request.GET.get('kind','movie')
    if kind not in ('movie','tv'): raise Http404
    ranked, emerging=chart_rows(kind)
    return render(request,'library/charts.html',{'kind':kind,'ranked':ranked,'emerging':emerging,'minimum':MIN_VOTES,'weight':PRIOR_WEIGHT})

@login_required(login_url='accounts:login')
@require_GET
def related(request,kind,tmdb_id):
    valid_title(kind,tmdb_id)
    target=request.GET.get('target','movie' if kind=='tv' else 'tv')
    if target not in ('movie','tv'): raise Http404
    error=''; rows=[]; failure=None
    try:
        saved = TitleMetadata.objects.filter(kind=kind, tmdb_id=tmdb_id).values_list('genres', flat=True).first()
        rows = recommendations(kind, tmdb_id, target, saved_genres=saved)
    except tmdb.TMDBError as exc:
        logger.warning('Related titles %s/%s -> %s: status=%s', kind, tmdb_id, target, exc.status or 'unclassified')
        failure = exc
        error = str(exc)
        if exc.status:
            error += f' (Service code {exc.status})'
    ctx={'rows':rows,'error':error,'source_kind':kind,'source_id':tmdb_id,'target':target}
    return mark_retry(render(request,'library/related_results.html' if request.GET.get('fragment')=='1' else 'library/related_page.html',ctx,status=503 if error else 200),failure)
