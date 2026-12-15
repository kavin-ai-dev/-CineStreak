from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Count
from django.http import Http404, HttpResponseBadRequest, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST
from .models import Entry, EpisodeLog
from . import tmdb
from .recovery72 import mark_retry
from .intelligence92 import episode_rows, season_summary, cached_rank
from .rank93 import annotate, positions


def valid_title(kind, tmdb_id):
    if kind not in Entry.Kind.values or not 0 < tmdb_id <= 2147483647:
        raise Http404

@login_required(login_url='accounts:login')
@require_GET
def discover(request):
    q = request.GET.get('q','').strip()[:120]
    results, error = [], ''
    if q:
        try:
            results = annotate(tmdb.search(q))
        except tmdb.TMDBError as exc:
            error = str(exc)
    return render(request,'library/discover.html',{'q':q,'results':results,'error':error,'featured':next((r for r in results if r.get('title','').casefold()==q.casefold() and r.get('backdrop')),None) or next((r for r in results if r.get('backdrop')),None)})

@login_required(login_url='accounts:login')
@require_GET
def suggestions(request):
    q = request.GET.get('q', '').strip()[:120]
    if len(q) < 1:
        return JsonResponse({'results': []})
    try:
        matches = annotate(tmdb.search(q)[:7])
    except tmdb.TMDBError as exc:
        return JsonResponse({'results': [], 'error': str(exc)}, status=503)
    return JsonResponse({'results': [
        {'title': item['title'], 'year': item['year'], 'kind': item['kind'],
         'rank93': item.get('rank93'), 'poster': item['poster'], 'backdrop':item.get('backdrop',''), 'url': reverse('library:detail', args=[item['kind'], item['tmdb_id']])}
        for item in matches
    ]})

@login_required(login_url='accounts:login')
@require_GET
def detail(request, kind, tmdb_id):
    valid_title(kind,tmdb_id)
    entry = Entry.objects.filter(user=request.user,kind=kind,tmdb_id=tmdb_id).first()
    title, error, episodes, selected = None, '', [], None
    episode_error = ''
    failure = None
    expected_count = None
    quick = request.GET.get('quick') == '1' and 'season' not in request.GET
    fragment = request.GET.get('fragment') == '1'
    cached_full = None
    if quick and request.GET.get('full') != '1' and not fragment:
        cached_title = tmdb.preview(kind, tmdb_id)
        if cached_title and cached_title.get('partial_details') is False:
            cached_full = cached_title
        elif cached_title:
            from accounts.network57 import favourite_context
            return render(request, 'library/preview.html', {'title':cached_title, 'global_rank92':cached_rank(kind,tmdb_id), 'rank93':positions(kind).get(tmdb_id), **favourite_context(request.user,kind,tmdb_id)})
    try:
        title = cached_full or (tmdb.preview(kind,tmdb_id) if fragment else None)
        if not title or (fragment and not title.get('seasons')):
            title = tmdb.details(kind,tmdb_id)
        if kind=='tv' and title['seasons']:
            allowed = [s['season_number'] for s in title['seasons']]
            try:
                selected = int(request.GET.get('season',allowed[0]))
            except ValueError:
                return HttpResponseBadRequest('Invalid season.')
            if selected not in allowed:
                return HttpResponseBadRequest('Invalid season.')
            watched = set(entry.episodes.filter(season=selected).values_list('episode',flat=True)) if entry else set()
            expected_count = next((s.get('episode_count') for s in title['seasons'] if s['season_number'] == selected), None)
            try:
                if not quick:
                    episodes = episode_rows(tmdb.season_episodes(tmdb_id,selected), watched)
                if not quick and expected_count and len(episodes) < expected_count:
                    episode_error = 'The movie service returned incomplete episode data. Try again; only confirmed episodes are shown.'
            except tmdb.TMDBError as exc:
                episode_error = str(exc)
    except tmdb.TMDBError as exc:
        failure = exc
        error = str(exc)
    partial_title = tmdb.preview(kind,tmdb_id) if error and not title and not fragment else None
    context = {'partial_title':partial_title,'title':title,'entry':entry,'error':error,'episodes':episodes,'season_summary':season_summary(episodes),'selected':selected,'episode_error':episode_error,'expected_count':expected_count,'lazy_episodes':quick}
    if fragment:
        if not title or kind != 'tv' or selected is None:
            return HttpResponseBadRequest('Episodes unavailable.')
        return render(request, 'library/episode_grid.html', context)
    if title:
        context['global_rank92'] = cached_rank(kind,tmdb_id)
        context['rank93'] = positions(kind).get(tmdb_id)
        from .identity import remember
        remember(kind, tmdb_id, title)
        from .reviews import review_context
        context.update(review_context(request, kind, tmdb_id))
        from accounts.network57 import favourite_context
        context.update(favourite_context(request.user,kind,tmdb_id))
        from accounts.social import shared_entries
        context['friends_watching'] = shared_entries(request.user, kind, tmdb_id)
    if partial_title:
        context['global_rank92'] = cached_rank(kind,tmdb_id)
        context['rank93'] = positions(kind).get(tmdb_id)
        from accounts.network57 import favourite_context
        context.update(favourite_context(request.user,kind,tmdb_id))
    return mark_retry(render(request,'library/detail.html',context,status=503 if error and not title else 200),failure)

@login_required(login_url='accounts:login')
@require_POST
def save_title(request, kind, tmdb_id):
    valid_title(kind,tmdb_id)
    status = request.POST.get('status')
    if status not in Entry.Status.values or (kind=='movie' and status=='watching'):
        return HttpResponseBadRequest('Invalid status.')
    try:
        title = tmdb.details(kind,tmdb_id)
    except tmdb.TMDBError as exc:
        messages.error(request,str(exc))
        return redirect('library:detail',kind=kind,tmdb_id=tmdb_id)
    from .identity import remember
    with transaction.atomic():
        remember(kind, tmdb_id, title)
        entry, _ = Entry.objects.get_or_create(user=request.user,kind=kind,tmdb_id=tmdb_id,defaults={'title':title['title'],'poster':title['poster'],'year':title['year']})
        entry.status = status
        if status=='watched' and not entry.completed_at:
            entry.completed_at = timezone.now()
        elif status!='watched':
            entry.completed_at = None
        entry.save()
    messages.success(request,'Saved to your cinema journey.')
    return redirect('library:detail',kind=kind,tmdb_id=tmdb_id)

@login_required(login_url='accounts:login')
@require_POST
def log_episode(request, tmdb_id, season, episode):
    valid_title('tv',tmdb_id)
    if not 0 < season <= 10000 or not 0 < episode <= 100000:
        raise Http404
    action = request.POST.get('action')
    if action not in ('mark','undo'):
        return HttpResponseBadRequest('Invalid action.')
    url = reverse('library:detail',args=['tv',tmdb_id])+f'?season={season}'
    if action=='undo':
        EpisodeLog.objects.filter(entry__user=request.user,entry__kind='tv',entry__tmdb_id=tmdb_id,season=season,episode=episode).delete()
        return redirect(url)
    try:
        title = tmdb.details('tv',tmdb_id)
        if season not in [s['season_number'] for s in title['seasons']] or episode not in [e['episode_number'] for e in tmdb.season_episodes(tmdb_id,season)]:
            raise Http404
    except tmdb.TMDBError as exc:
        messages.error(request,str(exc))
        return redirect(url)
    from .identity import remember
    with transaction.atomic():
        remember('tv', tmdb_id, title)
        entry, _ = Entry.objects.get_or_create(user=request.user,kind='tv',tmdb_id=tmdb_id,defaults={'title':title['title'],'poster':title['poster'],'year':title['year'],'status':'watching'})
        EpisodeLog.objects.get_or_create(entry=entry,season=season,episode=episode)
        if entry.status=='planned':
            entry.status='watching'
            entry.save()
    return redirect(url)

@login_required(login_url='accounts:login')
@require_GET
def journey(request):
    status = request.GET.get('status','all')
    entries = Entry.objects.filter(user=request.user).annotate(episode_count=Count('episodes'))
    if status in Entry.Status.values:
        entries = entries.filter(status=status)
    return render(request,'library/journey.html',{'entries':entries,'selected_status':status})

@login_required(login_url='accounts:login')
@require_POST
def remove(request, pk):
    entry = get_object_or_404(Entry,user=request.user,pk=pk)
    entry.delete()
    messages.success(request,'Removed from your journey, including any episode logs for this title.')
    return redirect('library:journey')

@require_GET
def credits(request):
    return render(request,'library/credits.html')

@login_required(login_url='accounts:login')
@require_GET
def person(request, person_id):
    if not 0 < person_id <= 2147483647:
        raise Http404
    try:
        profile = tmdb.person_details(person_id)
    except tmdb.TMDBError as exc:
        return render(request,'library/person.html',{'error':str(exc)},status=503)
    return render(request,'library/person.html',{'person':profile})


def public_card(item):
    return {'title':item['title'],'year':item['year'],'release_display':item.get('release_display',''),'release_label':item.get('release_label',''),'upcoming':item.get('upcoming',False),'kind':item['kind'],'poster':item['poster'],'backdrop':item.get('backdrop',''),'url':reverse('library:detail',args=[item['kind'],item['tmdb_id']])}

@login_required(login_url='accounts:login')
@require_GET
def shelves(request, name):
    if name not in tmdb.SHELVES: raise Http404
    try:
        return JsonResponse({'results':[public_card(r) for r in tmdb.shelf(name)]})
    except tmdb.TMDBError as exc:
        return mark_retry(JsonResponse({'results':[],'error':str(exc)},status=503),exc)

@require_GET
def home_art(request):
    # Fixed catalog only; no arbitrary anonymous search endpoint.
    try:
        rows = tmdb.shelf('popular')
    except tmdb.TMDBError:
        rows = []
    return JsonResponse({'results':[public_card(r) for r in rows[:8]]})

@login_required(login_url='accounts:login')
@require_GET
def profile_art(request):
    from accounts.watching92 import selected_entry
    entry = selected_entry(request.user)
    if not entry: return JsonResponse({'backdrop':''})
    try:
        title = tmdb.preview(entry.kind,entry.tmdb_id) or {}
        if not title.get('backdrop'): title = tmdb.details(entry.kind,entry.tmdb_id)
        return JsonResponse({'backdrop':title.get('backdrop') or entry.poster})
    except tmdb.TMDBError:
        return JsonResponse({'backdrop':entry.poster})



@login_required(login_url='accounts:login')
@require_GET
def explore(request):
    from . import explore60
    from urllib.parse import urlencode
    kind=request.GET.get('kind','movie')
    if kind not in ('movie','tv'): kind='movie'
    language=request.GET.get('language',''); country=request.GET.get('country','')
    if language not in tmdb.LANGUAGES: language=''
    if country not in tmdb.COUNTRIES: country=''
    director=request.GET.get('director','').strip()[:100]
    genre=request.GET.get('genre','').strip()[:100]
    sort=request.GET.get('sort','popular')
    if sort not in ('popular','rated','new','trending','upcoming'): sort='popular'
    try: page=max(1,min(500,int(request.GET.get('page','1'))))
    except ValueError: page=1
    rows, people, error, note, total=[], [], '', '', 1
    if request.GET:
        try:
            if director: people=tmdb.directors(director)
            elif not genre and sort=='popular' and page==1 and 'sort' not in request.GET:
                # Preserve existing integrations and legacy filter links.
                rows=tmdb.filtered_titles(kind,language,country)
            else: rows,total,note=explore60.browse(kind,language,country,genre,sort,page)
        except (tmdb.TMDBError,ValueError) as exc: error=str(exc)
    query=dict(kind=kind,language=language,country=country,genre=genre,sort=sort)
    return render(request,'library/explore.html',{'results':rows,'people':people,'error':error,'kind':kind,'language':language,'country':country,'director':director,'languages':tmdb.LANGUAGES,'countries':tmdb.COUNTRIES,'searched':bool(request.GET),'genre':genre,'presets':explore60.PRESETS,'sort':sort,'note':note,'page':page,'previous':urlencode(dict(query,page=page-1)) if page>1 and not director else '', 'next_page':urlencode(dict(query,page=page+1)) if page<total and not director else ''})