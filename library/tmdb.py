"""Server-side TMDB API client. Never expose the read token to templates."""
import json
import os
import re
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from django.core.cache import cache
from . import local55, release63

class TMDBError(Exception):
    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status

# Bound network traffic across simultaneous browser requests. All locks are process-local.
import hashlib
import threading
import time
import logging
import random
from contextlib import contextmanager

logger = logging.getLogger(__name__)
_guard = threading.Lock()
_inflight = {}
_slots = threading.BoundedSemaphore(3)
_RATE_KEY = 'cs36:rate-limit'

def _rejected_key(token, alternate):
    return 'cs58:rejected:' + hashlib.sha256((token+'\0'+alternate).encode()).hexdigest()

def _request(path, query, token):
    return Request('https://api.themoviedb.org/3/'+path+('?' + query if query else ''), headers={'Authorization':'Bearer '+token,'Accept':'application/json','User-Agent':'CineStreak/0.5.8'})


@contextmanager
def _request_lock(key):
    with _guard:
        record = _inflight.setdefault(key, [threading.Lock(), 0])
        record[1] += 1
    acquired = False
    try:
        acquired = record[0].acquire(timeout=12)
        yield acquired
    finally:
        if acquired:
            record[0].release()
        with _guard:
            record[1] -= 1
            if not record[1]:
                _inflight.pop(key, None)


def fetch(path, *, refresh=False, **params):
    query = urlencode(sorted(params.items()))
    key = 'cs34:' + hashlib.sha256((path+'?'+query).encode()).hexdigest()
    saved = cache.get(key)
    if saved is not None and not refresh:
        return saved
    stale = cache.get(key+':stale')
    disk_fresh, disk_stale = local55.read(key,path)
    if disk_fresh is not None and not refresh: return disk_fresh
    if stale is None: stale = disk_stale
    token = local55.read_token()
    alternate = local55.read_local_token() if token else ''
    if alternate == token: alternate = ''
    if token and alternate and cache.get(_rejected_key(token, alternate)):
        token, alternate = alternate, ''
    if not token:
        if stale is not None: return stale
        raise TMDBError('Movie service is not configured. Set your TMDB token.')
    if cache.get(_RATE_KEY):
        if stale is not None: return stale
        raise TMDBError('Movie service is temporarily rate limited. Please try again shortly.', status=429)
    with _request_lock(key) as acquired:
        saved = cache.get(key)
        if saved is not None and not refresh: return saved
        if not acquired:
            if stale is not None: return stale
            raise TMDBError('Still loading this title. Please retry shortly.', status=503)
        req = _request(path, query, token)
        for attempt in range(3):
            if cache.get(_RATE_KEY):
                if stale is not None: return stale
                raise TMDBError('Movie service is temporarily rate limited. Please try again shortly.', status=429)
            if not _slots.acquire(timeout=5):
                if stale is not None: return stale
                raise TMDBError('Movie requests are queued. Please try again shortly.', status=503)
            try:
                try:
                    with urlopen(req,timeout=3.5) as response:
                        data = json.loads(response.read(4_000_000))
                except HTTPError as exc:
                    if exc.code != 401 or not alternate: raise
                    # An old environment token can shadow a valid saved token.
                    # Retry once with the other configured credential, never on 403.
                    logger.warning('TMDB HTTP 401; checking saved local credential')
                    rejected = token
                    token, alternate = alternate, ''
                    req = _request(path, query, token)
                    with urlopen(req,timeout=3.5) as response:
                        data = json.loads(response.read(4_000_000))
                    if isinstance(data, dict): cache.set(_rejected_key(rejected, token), True, 300)
                if not isinstance(data,dict): raise ValueError('Invalid response')
                cache.set(key,data,900 if path.startswith(('trending/','discover/')) else 1800 if path.startswith('search/') else 7200)
                cache.set(key+':stale',data,86400)
                local55.save(key,path,data)
                return data
            except HTTPError as exc:
                if exc.code == 401:
                    logger.warning('TMDB HTTP 401: credential rejected')
                    if stale is not None: return stale
                    raise TMDBError('Live cinema data is temporarily unavailable. The API credential needs attention. Your saved journey is safe.', status=401) from None
                if exc.code == 403:
                    logger.warning('TMDB HTTP 403: request forbidden')
                    if stale is not None: return stale
                    raise TMDBError('The movie service denied access to this request. Try another title or check service permissions.', status=403) from None
                if exc.code == 404: raise TMDBError('This title or season is not available.', status=404) from None
                if exc.code == 429:
                    try: delay = max(1, int(exc.headers.get('Retry-After','15')))
                    except (ValueError, TypeError, AttributeError): delay = 15
                    cache.set(_RATE_KEY,True,delay)
                    logger.warning('TMDB rate limit; pausing upstream requests for %s seconds',delay)
                    if stale is not None: return stale
                    raise TMDBError('Movie service is temporarily rate limited. Please try again shortly.', status=429) from None
                if exc.code < 500: raise TMDBError('Movie service rejected this request.', status=exc.code) from None
                logger.warning('TMDB HTTP %s (attempt %s)',exc.code,attempt+1)
            except (URLError,OSError,ValueError) as exc:
                reason = getattr(exc,'reason',exc)
                logger.warning('TMDB connection: %s (attempt %s)',type(reason).__name__,attempt+1)
            finally:
                _slots.release()
            if stale is not None and not refresh: return stale
            if attempt < 2: time.sleep((.15 if attempt == 0 else .35)+random.uniform(0,.08))
        if stale is not None: return stale
        raise TMDBError('Movie service connection interrupted. Try again; your saved viewing history is safe.', status=503)

def poster_url(path):
    return 'https://image.tmdb.org/t/p/w342'+path if isinstance(path,str) and re.fullmatch(r'/[A-Za-z0-9_-]+\.(jpg|jpeg|png|webp)',path) else ''

def backdrop_url(path, size='w1280'):
    return 'https://image.tmdb.org/t/p/'+size+path if isinstance(path,str) and re.fullmatch(r'/[A-Za-z0-9_-]+\.(jpg|jpeg|png|webp)',path) and size in ('w780','w1280','original') else ''

def preview(kind, tmdb_id):
    return cache.get(f'tmdb-preview:{kind}:{tmdb_id}')

def normalize(data, kind):
    title = data.get('title') if kind=='movie' else data.get('name')
    date = data.get('release_date') if kind=='movie' else data.get('first_air_date')
    dates=release63.date_fields(date,kind)
    return {**dates,'kind':kind,'tmdb_id':data['id'],'title':(title or 'Untitled')[:300], 'poster':poster_url(data.get('poster_path')), 'year':dates['release_date'][:4], 'overview':data.get('overview') or '', 'genre_ids':[g for g in (data.get('genre_ids') or []) if isinstance(g,int)], 'backdrop':backdrop_url(data.get('backdrop_path')), 'backdrop_small':backdrop_url(data.get('backdrop_path'),'w780'), 'seasons':[s for s in data.get('seasons',[]) if s.get('season_number',0)>0]}

def search(query):
    data = fetch('search/multi',query=' '.join(query.split()).casefold(),include_adult='false',language='en-US',page=1)
    rows = [normalize(row,row['media_type']) for row in data.get('results',[]) if row.get('media_type') in ('movie','tv') and row.get('id') and not row.get('adult')]
    for row in rows:
        key = f"tmdb-preview:{row['kind']}:{row['tmdb_id']}"
        if not cache.get(key): cache.set(key,row,86400)
    return rows

def details(kind, tmdb_id):
    append = 'credits,external_ids,watch/providers,videos'
    if kind == 'tv':
        append += ',aggregate_credits'
    else:
        append += ',release_dates'
    partial = False
    try:
        data = fetch(f'{kind}/{tmdb_id}',language='en-US',append_to_response=append)
    except TMDBError as exc:
        # A smaller request may succeed when the combined metadata request is rejected.
        # Do not retry invalid credentials, rate limits or missing titles.
        if exc.status not in (400,403,503):
            raise
        data = fetch(f'{kind}/{tmdb_id}',language='en-US')
        partial = True
    if data.get('id') != tmdb_id:
        raise TMDBError('The movie service returned incomplete title information.')
    if data.get('adult'):
        raise TMDBError('This title is not available in CineStreak.')
    result = normalize(data,kind)
    result['partial_details'] = partial
    result['regional_releases'] = release63.regional_theatrical(data) if kind=='movie' else []
    result['next_episode'] = release63.next_episode(data) if kind=='tv' else None
    credits = data.get('credits') or {}
    cast = title_cast(data, kind)
    crew = credits.get('crew') or []
    leads = [row for row in crew if row.get('job') == 'Director'] if kind == 'movie' else data.get('created_by') or []
    result.update(cast=cast, leads=[person_card(row) for row in leads if valid_person(row)],
                  genres=[g['name'] for g in data.get('genres', []) if g.get('name')],
                  runtime=data.get('runtime'), season_count=data.get('number_of_seasons'),
                  rating=data.get('vote_average') if data.get('vote_count',0) else None,
                  vote_count=data.get('vote_count',0),
                  imdb=imdb_url(data.get('imdb_id') or (data.get('external_ids') or {}).get('imdb_id'), 'title'))
    result['providers'] = provider_groups(data)
    result['trailer'] = official_trailer(data)
    result['language'] = data.get('original_language','').upper()
    result['countries'] = [c for c in data.get('origin_country',[]) if isinstance(c,str)] or [c.get('iso_3166_1','') for c in data.get('production_countries',[]) if isinstance(c,dict)]
    cache.set(f"tmdb-preview:{kind}:{tmdb_id}", result, 300 if partial else 86400)
    return result

def title_cast(data, kind):
    """Prefer all-season TV credits, retaining regular credits as a fallback."""
    groups = []
    if kind == 'tv':
        groups.append((data.get('aggregate_credits') or {}).get('cast') or [])
    groups.append((data.get('credits') or {}).get('cast') or [])
    people = {}
    for rows in groups:
        for row in rows:
            if not valid_person(row):
                continue
            card = person_card(row)
            if not card['character']:
                # Only the first credited role: avoid revealing later identities.
                roles = row.get('roles') or []
                card['character'] = next((r['character'] for r in roles if isinstance(r, dict) and isinstance(r.get('character'), str) and r['character']), '')
            current = people.setdefault(card['id'], card)
            if not current['photo']:
                current['photo'] = card['photo']
            if not current['character']:
                current['character'] = card['character']
    return list(people.values())

def imdb_url(value, category):
    prefix = 'tt' if category == 'title' else 'nm'
    if isinstance(value,str) and re.fullmatch(prefix+r'[0-9]+',value):
        return f'https://www.imdb.com/{category}/{value}/'
    return ''

def valid_person(row):
    return isinstance(row,dict) and isinstance(row.get('id'),int) and 0 < row['id'] <= 2147483647 and not row.get('adult') and bool(row.get('name'))

def person_card(row):
    return {'id':row['id'], 'name':row['name'], 'photo':poster_url(row.get('profile_path')), 'character':row.get('character') or ''}

def person_details(person_id):
    data = fetch(f'person/{person_id}',language='en-US',append_to_response='combined_credits,external_ids')
    if data.get('adult'):
        raise TMDBError('This person is not available in CineStreak.')
    person = {'name':data.get('name') or 'Unknown person', 'photo':poster_url(data.get('profile_path')),
              'biography':data.get('biography') or '', 'birthday':data.get('birthday'), 'deathday':data.get('deathday'),
              'birthplace':data.get('place_of_birth'), 'department':data.get('known_for_department'),
              'imdb':imdb_url(data.get('imdb_id') or (data.get('external_ids') or {}).get('imdb_id'),'name')}
    acting, directing = {}, {}
    credits = data.get('combined_credits') or {}
    for rows, target, directing_only in [(credits.get('cast') or [],acting,False),(credits.get('crew') or [],directing,True)]:
        for row in rows:
            kind = row.get('media_type')
            if kind not in ('movie','tv') or not isinstance(row.get('id'),int) or not 0 < row['id'] <= 2147483647 or row.get('adult') or (directing_only and row.get('job') != 'Director'):
                continue
            key = (kind,row['id'])
            if key not in target:
                item = normalize(row,kind)
                item['roles'] = []
                target[key] = item
                preview_key = f"tmdb-preview:{kind}:{row['id']}"
                if cache.get(preview_key) is None: cache.set(preview_key,item,86400)
            role = row.get('character') if not directing_only else 'Director'
            if role and role not in target[key]['roles']:
                target[key]['roles'].append(role)
    def sorted_rows(group):
        return sorted(group.values(),key=lambda r:(r['year'],r['title']),reverse=True)
    person['movies'] = [r for r in sorted_rows(acting) if r['kind']=='movie']
    person['series'] = [r for r in sorted_rows(acting) if r['kind']=='tv']
    person['directed'] = sorted_rows(directing)
    person['credits_available'] = 'combined_credits' in data
    # Use only the selected person's portrait. Film artwork may feature someone else.
    person['backdrop'] = person['photo'].replace('/t/p/w342/', '/t/p/h632/') if person['photo'] else ''
    return person

def season_episodes(tmdb_id, season):
    path = f'tv/{tmdb_id}/season/{season}'
    data = fetch(path, language='en-US')
    episodes = [e for e in (data.get('episodes') or []) if isinstance(e, dict) and isinstance(e.get('episode_number'), int) and e['episode_number'] > 0]
    if not episodes:
        # Retry without relying on a possibly empty cached response.
        data = fetch(path, refresh=True)
        episodes = [e for e in (data.get('episodes') or []) if isinstance(e, dict) and isinstance(e.get('episode_number'), int) and e['episode_number'] > 0]
    return sorted(episodes, key=lambda e: e['episode_number'])


SHELVES = {'popular': ('tv', None), 'crime': ('tv', 80), 'horror': ('movie', 27), 'action': ('movie', 28), 'drama': ('tv', 18), 'scifi': ('movie', 878), 'anime': ('tv', 16), 'animefilms': ('movie', 16)}

def shelf(name):
    kind, genre = SHELVES[name]
    params = {'language':'en-US','include_adult':'false','sort_by':'popularity.desc','page':1}
    if genre: params['with_genres'] = genre
    if name in ('anime','animefilms'): params['with_original_language'] = 'ja'
    data = fetch('discover/'+kind, **params)
    rows = [normalize(r,kind) for r in data.get('results',[]) if isinstance(r,dict) and isinstance(r.get('id'),int) and r['id']>0 and not r.get('adult')][:16]
    for row in rows:
        key = f"tmdb-preview:{kind}:{row['tmdb_id']}"
        if not cache.get(key): cache.set(key,row,86400)
    return rows


def provider_groups(data):
    payload = data.get('watch/providers') or {}
    region = (payload.get('results') or {}).get('IN') or {}
    groups = []
    for key, label in [('flatrate','Subscription'),('free','Free'),('ads','With ads'),('rent','Rent'),('buy','Buy')]:
        rows = []
        for r in region.get(key,[]) or []:
            if isinstance(r,dict) and r.get('provider_name'):
                rows.append({'name':r['provider_name'],'logo':poster_url(r.get('logo_path'))})
        if rows: groups.append({'label':label,'items':rows})
    return groups

def official_trailer(data):
    for row in (data.get('videos') or {}).get('results',[]):
        if row.get('site')=='YouTube' and row.get('official') is True and row.get('type') in ('Trailer','Teaser') and re.fullmatch(r'[A-Za-z0-9_-]{11}',str(row.get('key',''))):
            return 'https://www.youtube.com/watch?v='+row['key']
    return ''

LANGUAGES = {'ta':'Tamil','ml':'Malayalam','te':'Telugu','hi':'Hindi','kn':'Kannada','en':'English','ko':'Korean','ja':'Japanese','fr':'French','es':'Spanish'}
COUNTRIES = {'IN':'India','US':'United States','KR':'South Korea','GB':'United Kingdom','JP':'Japan','FR':'France','ES':'Spain'}

def filtered_titles(kind, language='', country=''):
    params={'language':'en-US','include_adult':'false','sort_by':'popularity.desc','page':1}
    if language in LANGUAGES: params['with_original_language']=language
    if country in COUNTRIES: params['with_origin_country']=country
    data=fetch('discover/'+kind,**params)
    rows=[normalize(r,kind) for r in data.get('results',[]) if isinstance(r,dict) and isinstance(r.get('id'),int) and r['id']>0 and not r.get('adult')]
    for r in rows:
        key = f"tmdb-preview:{kind}:{r['tmdb_id']}"
        if cache.get(key) is None: cache.set(key,r,86400)
    return rows

def directors(query):
    data=fetch('search/person',query=query,include_adult='false',language='en-US',page=1)
    return [person_card(r) for r in data.get('results',[]) if valid_person(r) and r.get('known_for_department')=='Directing'][:20]
