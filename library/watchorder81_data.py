"""Small curated cross-title guides; dates and sequence modes are distinct."""
from datetime import date

def step(kind, ident, title, date_label, note='', season=None):
    return dict(kind=kind, tmdb_id=ident, title=title, date_label=date_label, note=note, season=season)

BB=step('tv',1396,'Breaking Bad','2008–2013','Seasons 1–5.')
SAUL=step('tv',60059,'Better Call Saul','2015–2022','Seasons 1–6. Includes scenes spanning other points in the timeline.')
CAMINO=step('movie',559969,'El Camino: A Breaking Bad Movie','2019','Watch after Breaking Bad.')
FAST=tuple(step('movie',i,t,str(y)) for i,t,y in [(9799,'The Fast and the Furious',2001),(584,'2 Fast 2 Furious',2003),(9615,'The Fast and the Furious: Tokyo Drift',2006),(13804,'Fast & Furious',2009),(51497,'Fast Five',2011),(82992,'Fast & Furious 6',2013),(168259,'Furious 7',2015),(337339,'The Fate of the Furious',2017),(384018,'Fast & Furious Presents: Hobbs & Shaw',2019),(385128,'F9',2021),(385687,'Fast X',2023)])
PRISON=tuple(step('tv',2288,'Prison Break · Season '+str(n),y,('Includes The Final Break material if your provider presents it as the last two episodes.' if n==4 else ''),n) for n,y in [(1,'2005–2006'),(2,'2006–2007'),(3,'2007–2008'),(4,'2008–2009')])+(step('tv',2288,'The Final Break · check your provider','2009','Watch before Season 5 if not already included at the end of Season 4. Do not watch it twice.',4),step('tv',2288,'Prison Break · Season 5','2017','Original series continuation.',5))
GUIDES=(
 dict(slug='breaking-bad-world',name='Breaking Bad Universe',description='Breaking Bad, Better Call Saul and El Camino.',aliases='breaking bad better call saul el camino',recommended=(BB,CAMINO,SAUL),release=(BB,SAUL,CAMINO),story=None,note='Recommended for first-time viewers: finish Breaking Bad, then El Camino, then Better Call Saul. Release order here means title premiere order, not interleaved episodes. Better Call Saul spans multiple timelines, so we do not claim a single exact chronological title order.',source='https://www.amc.com/blogs/amc-premiere-date-el-camino-breaking-bad-marathon--1004392',extra_source='https://www.cinemablend.com/television/how-to-watch-breaking-bad-and-better-call-saul-in-order',theme='marvel',scope='2 series + 1 film'),
 dict(slug='prison-break-order',name='Prison Break',description='The original five seasons and The Final Break.',aliases='prison break final break',recommended=PRISON,release=None,story=None,note='Some platforms include The Final Break as the last two episodes of season 4. If so, skip the separate movie. This guide covers the original series only, not any later spin-off.',source='https://www.thepopverse.com/tv-prison-break-watch-order-release-chronological',theme='stars',scope='5 seasons + special'),
 dict(slug='fast-saga',name='Fast & Furious',description='Eleven released feature films through Fast X, including Hobbs & Shaw.',aliases='fast furious fast and furious tokyo drift hobbs shaw fast five f9 fast x',recommended=FAST,release=FAST,story=tuple(FAST[i] for i in (0,1,3,4,5,2,6,7,8,9,10)),note='Feature films through Fast X only. Shorts and later announced titles are excluded. Story order moves Tokyo Drift after Fast & Furious 6; overlapping events are simplified.',source='https://editorial.rottentomatoes.com/guide/fast-furious-movies-in-order/',theme='lcu',scope='11 films'),
)
from .guide_data82 import GUIDES as EXPANDED_GUIDES
GUIDES = GUIDES + EXPANDED_GUIDES
BY_SLUG={g['slug']:g for g in GUIDES}

def matches(g,q):
    words=' '.join(q.casefold().replace('&','and').split())
    hay=' '.join([g['name'],g['aliases'],g['description']]+[r['title'] for r in g['recommended']]).casefold().replace('&','and')
    return all(w in hay for w in words.split())

def curated_for(kind, ident):
    return next((g for g in GUIDES if g.get('auto',True) and g['slug']!='mcu-feature-films' and any(r['kind']==kind and r['tmdb_id']==ident for r in g['recommended'])),None)

def curated_order(g,mode):
    return (mode,g[mode]) if mode in ('recommended','release','story') and g.get(mode) else ('recommended',g['recommended'])

def valid_date(value):
    if not isinstance(value,str) or len(value)!=10: return ''
    try: return date.fromisoformat(value).isoformat()
    except ValueError: return ''

def collection_rows(parts,today):
    rows=[]; seen=set()
    for p in parts or []:
        if not isinstance(p,dict) or p.get('adult') or p.get('media_type','movie')!='movie': continue
        ident=p.get('id'); title=p.get('title')
        if type(ident) is not int or not 0<ident<=2147483647 or ident in seen or not isinstance(title,str) or not title.strip(): continue
        seen.add(ident); d=valid_date(p.get('release_date'))
        r=step('movie',ident,title[:300],d or 'Date TBA', 'Upcoming' if d and d>today else '')
        r.update(date=d,poster_path=p.get('poster_path'))
        rows.append(r)
    return sorted(rows,key=lambda r:(not bool(r['date']),r['date'],r['title'].casefold(),r['tmdb_id']))

def season_rows(ident,seasons,today):
    rows=[]; seen=set()
    for s in seasons or []:
        if not isinstance(s,dict): continue
        n=s.get('season_number')
        if type(n) is not int or not 0<n<=10000 or n in seen: continue
        seen.add(n); d=valid_date(s.get('air_date')); count=s.get('episode_count')
        note=(str(count)+' episodes' if type(count) is int and count>=0 else '')
        if d and d>today: note=('Upcoming · '+note).rstrip(' ·')
        rows.append(step('tv',ident,'Season '+str(n),d or 'Date TBA',note,n))
    return sorted(rows,key=lambda r:r['season'])


def curated_by_metadata(kind, data):
    # Resolve only intentionally unlinked rows, using both exact title and year.
    import unicodedata
    def normalize(value):
        return ''.join(c for c in unicodedata.normalize('NFKC', str(value)).casefold() if c.isalnum())
    name=normalize(data.get('title' if kind=='movie' else 'name') or '')
    year=valid_date(data.get('release_date' if kind=='movie' else 'first_air_date'))[:4]
    if not name or not year: return None
    candidates=[g for g in GUIDES if g.get('auto',True) and any(r['kind']==kind and r['tmdb_id'] is None and normalize(r['title'])==name and r['date_label']==year for r in g['recommended'])]
    return candidates[0] if len(candidates)==1 else None
