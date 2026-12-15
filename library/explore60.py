"""Validated genre search, with explicit cross-format approximations."""
import re
from django.core.cache import cache
from . import tmdb, release63
from .related import MOVIE, TV

PRESETS = ('Action','Adventure','Animation','Comedy','Crime','Crime thriller','Documentary','Drama','Family','Fantasy','History','Horror','Mystery','Romance','Science fiction','Thriller','War','Western')
ALIASES={'sci fi':'science fiction','scifi':'science fiction','sci-fi':'science fiction','romcom':'romance comedy','crime-thriller':'crime thriller','psychological thriller':'thriller','action adventure':'action adventure'}
APPROX={'action':10759,'adventure':10759,'fantasy':10765,'science fiction':10765,'war':10768,'history':10768,'horror':9648,'thriller':9648,'romance':18}

def parse_genres(term,kind):
    text=' '.join(term.casefold().strip().split())
    if not text: return '', ''
    text=ALIASES.get(text,text)
    parts=[]
    # Keep compound names such as science fiction and TV's exact genre names intact.
    for part in re.split(r'[,/+]+',text):
        part=ALIASES.get(part.strip(),part.strip())
        if part in MOVIE or part in TV: parts.append(part); continue
        part=part.replace('science fiction','science_fiction')
        parts.extend(p.replace('_',' ') for p in part.split())
    if not parts or len(parts)>5: raise ValueError('Choose one to five known genres.')
    ids=[]; notes=[]
    for part in parts:
        if kind=='movie':
            code=MOVIE.get(part)
        else:
            code=TV.get(part)
            if code is None and part in APPROX:
                code=APPROX[part]; notes.append(part)
        if code is None: raise ValueError('Unknown genre for this format. Choose a preset or type a known genre.')
        if code not in ids: ids.append(code)
    note='TV catalog approximation for '+', '.join(notes)+': TMDB groups or does not separately classify these genres.' if notes else ''
    return ','.join(map(str,ids)),note

def browse(kind,language,country,genre,sort,page):
    codes,note=parse_genres(genre,kind)
    if sort=='trending':
        return browse_trending(kind,language,country,codes,note,page)
    params={'language':'en-US','include_adult':'false','sort_by':{'popular':'popularity.desc','rated':'vote_average.desc','new':'primary_release_date.desc' if kind=='movie' else 'first_air_date.desc','upcoming':'primary_release_date.asc' if kind=='movie' else 'first_air_date.asc'}[sort],'page':page}
    if codes: params['with_genres']=codes
    if language in tmdb.LANGUAGES: params['with_original_language']=language
    if country in tmdb.COUNTRIES: params['with_origin_country']=country
    if sort=='rated': params['vote_count.gte']=100
    if sort=='new':
        from .daily55 import today
        params['primary_release_date.lte' if kind=='movie' else 'first_air_date.lte']=str(today())
    if sort=='upcoming':
        from .daily55 import today
        params['primary_release_date.gte' if kind=='movie' else 'first_air_date.gte']=str(today())
        note=' '.join(filter(None,[note,'Upcoming scheduled primary releases or series premieres. Dates may change; undated titles are excluded.']))
    data=tmdb.fetch('discover/'+kind,**params)
    rows=[]; seen=set()
    for raw in data.get('results',[]):
        if not isinstance(raw,dict) or type(raw.get('id')) is not int or not 0<raw['id']<=2147483647 or raw.get('adult') or raw['id'] in seen: continue
        if sort=='upcoming':
            listed=release63.parse_date(raw.get('release_date' if kind=='movie' else 'first_air_date'))
            if not listed or listed<today(): continue
        seen.add(raw['id']); item=tmdb.normalize(raw,kind)
        key=f"tmdb-preview:{kind}:{item['tmdb_id']}"
        if cache.get(key) is None: cache.set(key,item,86400)
        rows.append(item)
    total=data.get('total_pages',1)
    return rows, min(500,max(1,total)) if type(total) is int else 1,note



def browse_trending(kind,language,country,codes,note,page):
    data=tmdb.fetch('trending/'+kind+'/day',language='en-US',page=page)
    required={int(x) for x in codes.split(',') if x}
    rows=[]; seen=set()
    for raw in data.get('results',[]):
        if not isinstance(raw,dict) or type(raw.get('id')) is not int or not 0<raw['id']<=2147483647 or raw.get('adult') or raw['id'] in seen: continue
        if required and not required.issubset(raw.get('genre_ids') or []): continue
        if language and raw.get('original_language')!=language: continue
        if country and country not in (raw.get('origin_country') or []): continue
        seen.add(raw['id']); item=tmdb.normalize(raw,kind)
        key=f"tmdb-preview:{kind}:{item['tmdb_id']}"
        if cache.get(key) is None: cache.set(key,item,86400)
        rows.append(item)
    total=data.get('total_pages',1)
    message='Filters apply to this page of TMDB daily trends, not the entire catalog. Try Popular for broader matches.'
    if country: message+=' Titles without known country data are excluded.'
    return rows,min(500,max(1,total)) if type(total) is int else 1,' '.join(filter(None,[note,message]))
