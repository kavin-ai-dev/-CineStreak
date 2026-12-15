"""Bounded public chart snapshots. No live requests during rank lookups."""
import json
import os
import tempfile
from datetime import datetime, timezone
from functools import lru_cache
from django.contrib.auth.decorators import login_required
from django.http import Http404, JsonResponse
from django.shortcuts import render
from django.urls import reverse
from django.core.cache import cache
from django.conf import settings
import unicodedata
from django.views.decorators.http import require_GET
from django.views.decorators.cache import never_cache
from . import tmdb, local55
from .intelligence92 import rating_fields, MIN_CHART_VOTES
from .release63 import today, parse_date

LIMIT = 250
MAX_PAGES = 13
MAX_LIMIT = 10_000
CHART_SIZES = (10, 100, 250, 500, 1000, 5000, 10000)
PAGE_SIZE = 25
DEFAULT_SIZE = 1000
KINDS = ('movie', 'tv')
GENRES = {'movie': [(28,'Action'),(27,'Horror'),(9648,'Mystery'),(80,'Crime'),(53,'Thriller'),(878,'Science fiction'),(18,'Drama'),(35,'Comedy'),(16,'Animation'),(10749,'Romance')], 'tv': [(10759,'Action & Adventure'),(9648,'Mystery'),(80,'Crime'),(10765,'Sci-Fi & Fantasy'),(18,'Drama'),(35,'Comedy'),(16,'Animation'),(99,'Documentary')]}
LANGUAGES = [('en','English'),('ta','Tamil'),('ml','Malayalam'),('hi','Hindi'),('ko','Korean'),('ja','Japanese'),('es','Spanish'),('fr','French'),('de','German'),('te','Telugu')]

def build_snapshot(kind, limit=LIMIT):
    if kind not in KINDS: raise ValueError('Invalid chart kind')
    if type(limit) is not int or not 1 <= limit <= MAX_LIMIT: raise ValueError('Invalid chart size')
    max_pages = MAX_PAGES if limit == LIMIT else min(500, (limit+19)//20+10)
    cutoff=today(); date_field='primary_release_date.lte' if kind=='movie' else 'first_air_date.lte'
    rows=[]; seen=set(); pages=0
    for page in range(1, max_pages+1):
        data=tmdb.fetch('discover/'+kind, language='en-US',page=page,include_adult='false',sort_by='vote_average.desc', **{'vote_count.gte':MIN_CHART_VOTES,date_field:cutoff.isoformat()})
        raw_rows=data.get('results')
        if not isinstance(raw_rows,list) or data.get('page',page)!=page:
            raise tmdb.TMDBError('Incomplete chart response; previous snapshot retained.')
        pages=page
        for raw in raw_rows:
            if not isinstance(raw,dict): continue
            ident=raw.get('id'); title=raw.get('title' if kind=='movie' else 'name')
            release=parse_date(raw.get('release_date' if kind=='movie' else 'first_air_date'))
            rating=rating_fields(raw)
            if type(ident) is not int or ident<=0 or ident in seen or raw.get('adult') or not isinstance(title,str) or not title.strip() or release is None or release>cutoff or rating['rating'] is None or rating['votes']<MIN_CHART_VOTES: continue
            seen.add(ident)
            item=tmdb.normalize(raw,kind)
            lang=raw.get('original_language')
            rows.append({k:item[k] for k in ('kind','tmdb_id','title','poster','year','genre_ids')} | {'language':lang if isinstance(lang,str) else '', 'original_title':str(raw.get('original_title' if kind=='movie' else 'original_name') or '')[:300], 'rating':rating['rating'],'votes':rating['votes'],'rank':len(rows)+1})
            if len(rows)>=limit: break
        if len(rows)>=limit or not raw_rows or (type(data.get('total_pages')) is int and page>=data['total_pages']): break
    if not rows: raise tmdb.TMDBError('No eligible chart titles returned; previous snapshot retained.')
    return {'kind':kind,'assembled':datetime.now(timezone.utc).isoformat(timespec='seconds'),'pages':pages,'requested_limit':limit,'rows':rows}

def snapshot_path(kind):
    if kind not in KINDS: raise ValueError('Invalid chart kind')
    return local55.location()/('rank93-'+kind+'.json')

def save_snapshot(snapshot):
    if getattr(settings,'CINESTREAK_DATABASE_RANKINGS',False):
        from .cloudrank97 import save
        return save(snapshot)
    path=snapshot_path(snapshot['kind']); path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    temp=None
    try:
        with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=path.parent,delete=False) as f:
            temp=f.name; json.dump(snapshot,f,ensure_ascii=False); f.flush(); os.fsync(f.fileno())
        os.replace(temp,path)
        # Atomic replacement may retain the same size and timestamp on Windows.
        _read.cache_clear()
    finally:
        if temp and os.path.exists(temp): os.unlink(temp)

@lru_cache(maxsize=8)
def _read(path, mtime, size, device, inode, ctime):
    try:
        if size>16_000_000: return None
        data=json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(data,dict) or not isinstance(data.get('rows'),list) or len(data['rows'])>MAX_LIMIT or not isinstance(data.get('assembled'),str): return None
        return data
    except (OSError,ValueError): return None

def snapshot(kind):
    if getattr(settings,'CINESTREAK_DATABASE_RANKINGS',False):
        from .cloudrank97 import load
        return load(kind)
    path=snapshot_path(kind)
    try:
        stat=path.stat()
        return _read(path,stat.st_mtime_ns,stat.st_size,stat.st_dev,stat.st_ino,stat.st_ctime_ns)
    except OSError: return None

def positions(kind):
    data=snapshot(kind)
    return {r['tmdb_id']:r['rank'] for r in data['rows']} if data else {}

def annotate(rows):
    maps={}
    rows=[dict(item) for item in rows]
    for item in rows:
        kind=item.get('kind')
        if kind not in KINDS: continue
        if kind not in maps: maps[kind]=positions(kind)
        item['rank93']=maps[kind].get(item.get('tmdb_id'))
    return rows

def normalized(value):
    return unicodedata.normalize('NFKC', str(value or '')).casefold().strip()


def chart_matches(rows, query='', genre='', language='', size=DEFAULT_SIZE):
    term = normalized(query)
    def matches(row):
        names = [normalized(row.get('title')), normalized(row.get('original_title'))]
        return (row['rank'] <= size and
                (not term or any(n.startswith(term) if len(term)==1 else term in n for n in names)) and
                (not genre or genre in {str(g) for g in row.get('genre_ids', [])}) and
                (not language or row.get('language') == language))
    return [row for row in rows if matches(row)]


def public_row(row):
    return {**{k:row.get(k) for k in ('title','year','poster','rating','votes','rank')},
            'url':reverse('library:detail',args=[row['kind'],row['tmdb_id']])+'?quick=1',
            'tmdb_id':row['tmdb_id'],'kind':row['kind']}


def catalogue_rows(kind, query, page=1):
    if kind not in (*KINDS,'all') or not 1 <= page <= 500: raise ValueError('Invalid catalogue query')
    data=tmdb.fetch('search/'+('multi' if kind=='all' else kind), query=' '.join(query.split()).casefold(),
                    include_adult='false', language='en-US', page=page)
    if not isinstance(data.get('results'),list):
        raise tmdb.TMDBError('Incomplete catalogue response.')
    snapshots={k:snapshot(k) for k in (KINDS if kind=='all' else (kind,))}
    ranks={k:{r['tmdb_id']:r['rank'] for r in d['rows']} if d else {} for k,d in snapshots.items()}
    rows=[]; seen=set()
    for raw in data['results']:
        if not isinstance(raw,dict): continue
        row_kind=raw.get('media_type') if kind=='all' else kind
        if row_kind not in KINDS: continue
        ident=raw.get('id'); title=raw.get('title' if row_kind=='movie' else 'name')
        if type(ident) is not int or not 0 < ident <= 2147483647 or (row_kind,ident) in seen or raw.get('adult') or not isinstance(title,str) or not title.strip(): continue
        seen.add((row_kind,ident))
        item=tmdb.normalize(raw,row_kind)
        key=f'tmdb-preview:{row_kind}:{ident}'
        if not cache.get(key): cache.set(key,item,86400)
        rows.append({**public_row({**item,**rating_fields(raw),'rank':ranks[row_kind].get(ident)}),'indexed':snapshots[row_kind] is not None,'assembled':snapshots[row_kind]['assembled'] if snapshots[row_kind] else None})
    pages=data.get('total_pages')
    more=type(pages) is int and page<min(pages,500)
    return {'rows':rows,'more':more,'page':page,'indexed_count':sum(len(d['rows']) for d in snapshots.values() if d)}


def _kind(request):
    kind=request.GET.get('kind','tv')
    if kind not in KINDS: raise Http404
    return kind


def _integer(value, default, maximum):
    try: return min(maximum,max(1,int(value)))
    except (ValueError,TypeError): return default


def chart_page(kind, query='', genre='', language='', size=DEFAULT_SIZE, page=1):
    data=snapshot(kind)
    rows=chart_matches(data['rows'] if data else [],query,genre,language,size)
    start=(page-1)*PAGE_SIZE
    return {'rows':[public_row(r) for r in rows[start:start+PAGE_SIZE]],'total':len(rows),
            'more':start+PAGE_SIZE<len(rows),'page':page}


@login_required(login_url='accounts:login')
@require_GET
@never_cache
def chart_search(request):
    kind=_kind(request)
    return JsonResponse(chart_page(kind,request.GET.get('q','')[:120],request.GET.get('genre','')[:12],
        request.GET.get('language','')[:10],_integer(request.GET.get('size'),DEFAULT_SIZE,MAX_LIMIT),
        _integer(request.GET.get('page'),1,400)))


@login_required(login_url='accounts:login')
@require_GET
@never_cache
def catalogue_search(request):
    kind=request.GET.get('kind','all'); q=request.GET.get('q','').strip()[:120]
    if kind not in (*KINDS,'all'): raise Http404
    if not q: return JsonResponse({'rows':[],'more':False,'page':1})
    try:
        return JsonResponse(catalogue_rows(kind,q,_integer(request.GET.get('page'),1,500)))
    except tmdb.TMDBError:
        return JsonResponse({'rows':[],'more':False,'error':'Catalogue temporarily unavailable. Retry your search.'},status=503)


@login_required(login_url='accounts:login')
@require_GET
@never_cache
def finder(request):
    kind=_kind(request); data=snapshot(kind); q=request.GET.get('q','').strip()[:120]
    return render(request,'library/rank93.html',{'kind':kind,'snapshot':data,
        'indexed_count':len(data['rows']) if data else 0,'minimum':MIN_CHART_VOTES,
        'genres':GENRES[kind],'languages':LANGUAGES,'q':q,'sizes':CHART_SIZES,
        'initial':chart_page(kind,q)})
