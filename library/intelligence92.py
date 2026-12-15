"""Spoiler-free ratings, season comparison and a provider-specific chart."""
from math import isfinite
from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.http import Http404
from django.shortcuts import render
from django.views.decorators.http import require_GET
from django.views.decorators.cache import never_cache
from .release63 import today, parse_date
from . import tmdb

MIN_CHART_VOTES = 1000
SEASONS_PER_PAGE = 3


def rating_fields(raw):
    score, votes = raw.get('vote_average'), raw.get('vote_count')
    valid = (type(votes) is int and votes > 0 and type(score) in (float, int)
             and 0 <= score <= 10 and isfinite(score))
    score = float(score) if valid else None
    # CSS levels are deliberately discrete; no user-controlled style strings.
    level = 'unrated' if score is None else 'excellent' if score >= 9 else 'good' if score >= 8 else 'fair' if score >= 6 else 'low'
    return {'rating': score, 'votes': votes if valid else 0, 'level': level}


def episode_rows(raw, watched=()):
    watched = set(watched)
    rows = {}
    for ep in raw:
        if not isinstance(ep, dict): continue
        number = ep.get('episode_number')
        if type(number) is not int or number <= 0 or number in rows: continue
        rows[number] = {'number': number, 'watched': number in watched, **rating_fields(ep)}
    return [rows[n] for n in sorted(rows)]


def season_summary(rows):
    rated = [r for r in rows if r['rating'] is not None]
    if not rated: return {'average': None, 'rated_count': 0, 'best': None, 'top': []}
    ranked = sorted(rated, key=lambda r: (-r['rating'], -r['votes'], r['number']))
    return {'average': sum(r['rating'] for r in rated)/len(rated),
            'rated_count': len(rated), 'best': ranked[0], 'top': ranked[:5]}


def chart_key(kind):
    return 'cs92:chart:'+kind


def cached_rank(kind, tmdb_id):
    return (cache.get(chart_key(kind)) or {}).get(tmdb_id)


def top_chart(kind):
    if kind not in ('movie','tv'): raise Http404
    cutoff = today()
    day = cutoff.isoformat()
    date_field = 'primary_release_date.lte' if kind == 'movie' else 'first_air_date.lte'
    data = tmdb.fetch('discover/'+kind, language='en-US', page=1,
                      include_adult='false', sort_by='vote_average.desc',
                      **{'vote_count.gte': MIN_CHART_VOTES, date_field: day})
    rows = []
    seen = set()
    for raw in (data.get('results') or [])[:20]:
        if not isinstance(raw,dict): continue
        ident = raw.get('id')
        if type(ident) is not int or ident <= 0 or ident in seen or raw.get('adult'): continue
        release = parse_date(raw.get('release_date' if kind=='movie' else 'first_air_date'))
        if release is None or release > cutoff: continue
        rating = rating_fields(raw)
        if rating['rating'] is None or rating['votes'] < MIN_CHART_VOTES: continue
        seen.add(ident)
        rows.append({**tmdb.normalize(raw,kind), **rating, 'rank': len(rows)+1})
    # This is a CineStreak chart based on a TMDB query, not the official IMDb chart.
    cache.set(chart_key(kind), {r['tmdb_id']:r['rank'] for r in rows}, 900)
    return rows


@login_required(login_url='accounts:login')
@require_GET
@never_cache
def global_charts(request):
    kind=request.GET.get('kind','tv')
    if kind not in ('movie','tv'): raise Http404
    rows=[]; error=''
    try: rows=top_chart(kind)
    except tmdb.TMDBError as exc: error=str(exc)
    return render(request,'library/global92.html',{'kind':kind,'rows':rows,'error':error,'minimum':MIN_CHART_VOTES})


@login_required(login_url='accounts:login')
@require_GET
@never_cache
def compare(request, tmdb_id):
    if not 0 < tmdb_id <= 2147483647: raise Http404
    title=None; error=''; columns=[]; page=1; total_pages=1
    try:
        title=tmdb.preview('tv',tmdb_id) or {}
        if not title.get('seasons'): title=tmdb.details('tv',tmdb_id)
        seasons=sorted({s['season_number'] for s in title.get('seasons',[]) if type(s.get('season_number')) is int and s['season_number']>0})
        total_pages=max(1,(len(seasons)+SEASONS_PER_PAGE-1)//SEASONS_PER_PAGE)
        try: page=max(1,min(total_pages,int(request.GET.get('page','1'))))
        except (ValueError,OverflowError): page=1
        halted=False
        for season in seasons[(page-1)*SEASONS_PER_PAGE:page*SEASONS_PER_PAGE]:
            if halted:
                columns.append({'number':season,'rows':[],'summary':season_summary([]),'error':'Not loaded because the movie service is unavailable.'})
                continue
            try:
                rows=episode_rows(tmdb.season_episodes(tmdb_id,season))
                columns.append({'number':season,'rows':rows,'summary':season_summary(rows),'error':''})
            except tmdb.TMDBError as exc:
                columns.append({'number':season,'rows':[],'summary':season_summary([]),'error':str(exc)})
                # Do not hammer an unavailable or rate-limited upstream.
                if exc.status in (401,403,429): halted=True
    except tmdb.TMDBError as exc: error=str(exc)
    return render(request,'library/compare92.html',{'title':title,'tmdb_id':tmdb_id,'error':error,'columns':columns,'page':page,'total_pages':total_pages})
