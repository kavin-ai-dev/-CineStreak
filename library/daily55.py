"""Fresh discovery feeds and explainable, low-cost daily recommendations."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import hashlib
from django.core.cache import cache
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_GET
from django.views.decorators.cache import never_cache
from django.shortcuts import render
from django.http import JsonResponse, Http404
from . import tmdb
from .recovery72 import mark_retry
from .perf091 import public_pair
from .models import Entry, TitleMetadata
from .pulse61 import community_trends, featured_pick, trend_spotlights
from .related import target_genres
from .identity import taste_for
from .views import public_card

FEEDS = {
    'trending-movies':'Trending movies today', 'trending-series':'Trending series today',
    'recent-india':'Recent theatrical releases · India', 'upcoming-india':'Coming soon · India',
    'new-series':'New series · worldwide', 'upcoming-series':'Upcoming series · worldwide',
    'gem':'Hidden gems',
}

def today(): return datetime.now(ZoneInfo('Asia/Kolkata')).date()

def feed_spec(name, day):
    params={'language':'en-US','page':1}
    if name in ('trending-movies','trending-series'):
        kind='movie' if name.endswith('movies') else 'tv'
        return kind,'trending/'+kind+'/day',params
    params.update(include_adult='false',sort_by='popularity.desc')
    if name in ('recent-india','upcoming-india'):
        start,end=(day-timedelta(days=30),day) if name=='recent-india' else (day+timedelta(days=1),day+timedelta(days=120))
        params.update(region='IN',with_release_type='2|3',**{'release_date.gte':str(start),'release_date.lte':str(end)})
        return 'movie','discover/movie',params
    if name in ('new-series','upcoming-series'):
        start,end=(day-timedelta(days=60),day) if name=='new-series' else (day+timedelta(days=1),day+timedelta(days=120))
        params.update(**{'first_air_date.gte':str(start),'first_air_date.lte':str(end)})
        return 'tv','discover/tv',params
    if name=='gem':
        params.update(**{'vote_average.gte':7.5,'vote_count.gte':100,'vote_count.lte':2000,'primary_release_date.lte':str(day),'sort_by':'vote_average.desc'})
        return 'movie','discover/movie',params
    raise KeyError(name)

def rows_for(name, day):
    kind,path,params=feed_spec(name,day)
    data=tmdb.fetch(path,**params)
    rows=[]; seen=set()
    for raw in data.get('results',[]):
        if not isinstance(raw,dict) or type(raw.get('id')) is not int or not 0<raw['id']<=2147483647 or raw.get('adult') or raw['id'] in seen: continue
        date=raw.get('release_date' if kind=='movie' else 'first_air_date') or ''
        # Enforce date window locally as well; omit unknown dates from release shelves.
        if name in ('recent-india','upcoming-india','new-series','upcoming-series'):
            from datetime import date as date_type
            try: actual=date_type.fromisoformat(date)
            except (TypeError,ValueError): continue
            prefix='release_date' if kind=='movie' else 'first_air_date'
            if not params[prefix+'.gte']<=str(actual)<=params[prefix+'.lte']: continue
        if name=='gem' and not (100<=float(raw.get('vote_count') or 0)<=2000 and float(raw.get('vote_average') or 0)>=7.5): continue
        seen.add(raw['id']); item=tmdb.normalize(raw,kind)
        item.update(date=date,genre_ids=raw.get('genre_ids') or [],rating=raw.get('vote_average'),votes=raw.get('vote_count') or 0)
        key=f"tmdb-preview:{kind}:{item['tmdb_id']}"
        # Regional Discover dates are not primary release dates. Do not seed the shared title preview with them.
        if name in ('recent-india','upcoming-india'):
            item['release_label']='India theatrical date (TMDB)'
        elif cache.get(key) is None: cache.set(key,item,86400)
        rows.append(item)
    return rows[:20]

def daily_pick(rows,day,category):
    if not rows: return None
    # Stable ordering within the same candidate set; not simply the most popular every day.
    return min(rows[:12],key=lambda row:hashlib.sha256(f"{day}:{category}:{row['tmdb_id']}".encode()).hexdigest())

def personal_pick(rows,watched,genres):
    if not genres: return None
    ranked=[]
    for row in rows:
        if (row['kind'],row['tmdb_id']) in watched: continue
        matched=[g for g in genres if set(target_genres([g],row['kind'])).intersection(row['genre_ids'])]
        if matched: ranked.append((len(matched),row,matched))
    if not ranked: return None
    _,row,matched=max(ranked,key=lambda x:x[0])
    return {**row,'reason':'Matches your completed-title genres: '+', '.join(matched)}

@login_required(login_url='accounts:login')
@require_GET
def feed(request,name):
    if name not in FEEDS: raise Http404
    try:
        return JsonResponse({'results':[{**public_card(r),'date':r['date']} for r in rows_for(name,today())]})
    except tmdb.TMDBError as exc: return mark_retry(JsonResponse({'results':[],'error':'Catalog temporarily unavailable.'},status=503),exc)

@login_required(login_url='accounts:login')
@require_GET
@never_cache
def edition(request):
    day=today(); pools={}; errors=[]
    def read(name):
        try: return name, rows_for(name,day), False
        except tmdb.TMDBError: return name, [], True
    # Only public catalogue reads run in the worker. All user-specific queries
    # and rendering remain on the request thread.
    first, second=public_pair(lambda: read('trending-movies'),lambda: read('trending-series'))
    for name,rows,failed in (first,second,read('gem')):
        pools[name]=rows
        if failed: errors.append(name)
    picks=[]
    for name,label in [('trending-movies','Movie of the day'),('trending-series','Series of the day'),('gem','Hidden gem of the day')]:
        row=featured_pick(pools[name],day,name,daily_pick)
        if row: picks.append({**row,'label':label})
    taste=taste_for(request.user)
    watched=set(Entry.objects.filter(user=request.user,status='watched').values_list('kind','tmdb_id'))
    personal=personal_pick(pools['trending-movies']+pools['trending-series'],watched,[g['name'] for g in taste['taste_genres'][:3]])
    if personal: picks.append({**personal,'label':'For you'})
    return render(request,'library/daily55_cards.html',{'day':day,'picks':picks,'partial':bool(errors),'personal':personal,'spotlights':trend_spotlights(pools),'community':community_trends()})
