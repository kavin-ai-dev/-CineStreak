from django.contrib.auth.decorators import login_required
from django.http import Http404, JsonResponse
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_GET
from django.utils.cache import add_never_cache_headers
from .models import Entry, TitleMetadata
from . import tmdb
from .watchorder81_data import GUIDES as EXTRA_GUIDES, matches
from .guide_data80 import GUIDES, BY_SLUG, ordered_films, progress


def completed_ids(user, ids):
    return set(Entry.objects.filter(user=user,kind='movie',status=Entry.Status.WATCHED,tmdb_id__in=ids).values_list('tmdb_id',flat=True))


def private_render(request, template, context):
    response = render(request,template,context)
    add_never_cache_headers(response)
    return response


@login_required(login_url='accounts:login')
@require_GET
def index(request):
    ids = {f[0] for g in GUIDES for f in g['films']}
    watched = completed_ids(request.user,ids)
    cards = [dict(g, **progress(g['films'],watched)) for g in GUIDES]
    q = request.GET.get('q','').strip()[:100]
    category = request.GET.get('category','all')
    if category not in ('all','movies','series','anime','directors'): category='all'
    if category not in ('all','movies'): cards=[]
    if q:
        cards = [g for g in cards if q.casefold() in (g['name']+' '+g['description']+' '+' '.join(f[1] for f in g['films'])).casefold()]
    extra=[g for g in EXTRA_GUIDES if category_matches(g,category) and (not q or matches(g,q))]
    results=[]; search_error=False
    searched=bool(q and (request.GET.get('catalog')=='1' or (not cards and not extra)) and category not in ('anime','directors'))
    if searched:
        try: results=[r for r in tmdb.search(q) if result_matches(r,category)][:20]
        except tmdb.TMDBError: search_error=True
    return private_render(request,'library/guides80.html',{'guides':cards,'q':q,'extra_guides':extra,'results':results,'searched':searched,'search_error':search_error,'category':category,'categories':(('all','All guides'),('movies','Movies'),('series','Series'),('anime','Anime'),('directors','Directors'))})


@login_required(login_url='accounts:login')
@require_GET
def detail(request, slug):
    g = BY_SLUG.get(slug)
    if g is None:
        raise Http404
    mode = 'story' if request.GET.get('order')=='story' and g['story'] is not None else 'release'
    films = ordered_films(g,mode)
    ids = [f[0] for f in films]
    info = progress(films,completed_ids(request.user,ids))
    # Use only existing local public catalogue artwork; never fan out to TMDB here.
    posters = dict(TitleMetadata.objects.filter(kind='movie',tmdb_id__in=ids).values_list('tmdb_id','poster'))
    for row in info['rows']:
        poster = posters.get(row['tmdb_id'],'')
        row['poster'] = poster if isinstance(poster,str) and poster.startswith('https://image.tmdb.org/t/p/') else ''
    return private_render(request,'library/guide80_detail.html',dict(info,guide=g,mode=mode))


def category_matches(g, category):
    if category=='all': return True
    if category=='directors': return g.get('category')=='directors'
    if category=='anime': return g.get('category')=='anime'
    if g.get('category')=='directors': return False
    return any(r['kind']==('movie' if category=='movies' else 'tv') for r in g['recommended'])


def result_matches(r,category):
    # Anime/director categories apply to curated guides, not arbitrary catalogue results.
    return category=='all' or (category=='movies' and r['kind']=='movie') or (category=='series' and r['kind']=='tv')


def local_suggestions(q,category):
    q=q.casefold().strip()
    if not q: return []
    result=[]
    for g in GUIDES:
        if category not in ('all','movies'): continue
        names=[g['name']]+[f[1] for f in g['films']]
        for title in names:
            if title.casefold().startswith(q) or any(w.startswith(q) for w in title.casefold().split()):
                result.append(dict(title=title,subtitle=g['name'],url=reverse('library:guide_detail',args=[g['slug']])))
    for g in EXTRA_GUIDES:
        if not category_matches(g,category): continue
        for title in dict.fromkeys([g['name']]+[r['title'] for r in g['recommended'] if result_matches(r,category) or category in ('anime','directors')]):
            if title.casefold().startswith(q) or any(w.startswith(q) for w in title.casefold().split()):
                result.append(dict(title=title,subtitle=g['name'],url=reverse('library:watch_curated',args=[g['slug']])))
    return sorted(result,key=lambda r:(not r['title'].casefold().startswith(q),r['title'].casefold(),r['subtitle']))[:10]

@login_required(login_url='accounts:login')
@require_GET
def guide_suggestions(request):
    q=request.GET.get('q','').strip()[:100]
    category=request.GET.get('category','all')
    if category not in ('all','movies','series','anime','directors'): category='all'
    rows=local_suggestions(q,category)
    unavailable=False
    if q and request.GET.get('remote')=='1' and category not in ('anime','directors'):
        try:
            for item in tmdb.search(q):
                if not result_matches(item,category): continue
                rows.append(dict(title=item['title'],subtitle=('Film' if item['kind']=='movie' else 'Series')+' · '+str(item.get('year') or 'Date TBA'),url=reverse('library:watch_order',args=[item['kind'],item['tmdb_id']])))
                if len(rows)>=18: break
        except tmdb.TMDBError: unavailable=True
    response=JsonResponse({'results':rows,'catalogue_unavailable':unavailable})
    add_never_cache_headers(response)
    return response
