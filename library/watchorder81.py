from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import redirect
from django.utils import timezone
from django.views.decorators.http import require_GET
from . import tmdb
from .guides80 import private_render
from .guide_data80 import GUIDES as FILM_GUIDES
from .watchorder81_data import BY_SLUG, curated_for, curated_order, curated_by_metadata, collection_rows, season_rows
from .models import Entry


def show(request, **context):
    rows=[dict(r) for r in context.get('rows',[])]
    done=set(Entry.objects.filter(user=request.user,status=Entry.Status.WATCHED,tmdb_id__in={r['tmdb_id'] for r in rows if r['tmdb_id'] is not None}).values_list('kind','tmdb_id'))
    for r in rows:
        # A whole-series completion is not a per-season completion.
        r['watched']=not r.get('season') and not (context.get('guide',{}).get('slug')=='demon-slayer' and r['kind']=='tv') and (r['kind'],r['tmdb_id']) in done
        r['poster']=tmdb.poster_url(r.get('poster_path'))
    context['rows']=rows
    return private_render(request,'library/watchorder81.html',context)

@login_required(login_url='accounts:login')
@require_GET
def curated(request,slug):
    g=BY_SLUG.get(slug)
    if not g: raise Http404
    mode,rows=curated_order(g,request.GET.get('order','recommended'))
    return show(request,name=g['name'],note=g['note'],rows=rows,guide=g,mode=mode,origin='Curated watch guide')

@login_required(login_url='accounts:login')
@require_GET
def title_order(request,kind,tmdb_id):
    if kind not in ('movie','tv') or not 0<tmdb_id<=2147483647: raise Http404
    g=curated_for(kind,tmdb_id)
    if g: return redirect('library:watch_curated',slug=g['slug'])
    if kind=='movie':
        for f in FILM_GUIDES:
            if any(row[0]==tmdb_id for row in f['films']): return redirect('library:guide_detail',slug=f['slug'])
    from .watchorder81_data import BY_SLUG
    if any(r['kind']==kind and r['tmdb_id']==tmdb_id for r in BY_SLUG['mcu-feature-films']['recommended']):
        return redirect('library:watch_curated',slug='mcu-feature-films')
    try:
        data=tmdb.fetch(f'{kind}/{tmdb_id}',language='en-US')
        if data.get('id')!=tmdb_id or data.get('adult'): raise Http404
        resolved=curated_by_metadata(kind,data)
        if resolved: return redirect('library:watch_curated',slug=resolved['slug'])
        name=data.get('title' if kind=='movie' else 'name') or 'Watch order'
        today=timezone.localdate().isoformat()
        if kind=='tv':
            rows=season_rows(tmdb_id,data.get('seasons'),today)
            return show(request,name=name,rows=rows,origin='TMDB season order',note='Regular seasons in numbered order. Specials, related shows and fictional chronology may need a curated guide. Dates are season air dates when available.',empty='No numbered seasons are listed yet.')
        c=data.get('belongs_to_collection')
        cid=c.get('id') if isinstance(c,dict) else None
        if type(cid) is int and 0<cid<=2147483647:
            collection=tmdb.fetch(f'collection/{cid}',language='en-US')
            if collection.get('id')!=cid: raise tmdb.TMDBError('Collection data unavailable.')
            rows=collection_rows(collection.get('parts'),today)
            if not any(r['tmdb_id']==tmdb_id for r in rows):
                return show(request,name=name,origin='TMDB collection',note='The collection data does not yet include this film. We cannot provide a reliable sequence.',rows=[])
            return show(request,name=collection.get('name') or name,rows=rows,origin='TMDB collection · release order',note='Sorted by known primary release dates, with unknown dates last. Upcoming dates may change. This is not a verified fictional timeline; spin-offs may be missing.')
        return show(request,name=name,origin='Watch order',rows=[],note='No movie collection or curated guide was found for this title. It may be standalone, but we cannot verify that no prerequisites exist.')
    except tmdb.TMDBError:
        return show(request,name='Watch order temporarily unavailable',origin='Cinema Guides',rows=[],note='The catalogue could not be loaded. Your viewing history is safe. Try again later.',retry=True)
