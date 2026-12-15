"""Catalog metadata, transparent community charts, and descriptive taste statistics."""
from collections import Counter
from django.db.models import Avg, Count
from .models import Entry, Review, TitleMetadata
from . import tmdb


def remember(kind, tmdb_id, data):
    if not data or not data.get('title'): return
    defaults = {key: str(data.get(key) or '')[:limit] for key,limit in [('title',300),('poster',200),('year',4)]}
    if 'genres' in data: defaults['genres'] = [g[:80] for g in data['genres'] if isinstance(g,str)][:30]
    if 'language' in data: defaults['language'] = str(data['language'] or '')[:12]
    existing=TitleMetadata.objects.filter(kind=kind,tmdb_id=tmdb_id).first()
    if existing and all(getattr(existing,key)==value for key,value in defaults.items()): return
    TitleMetadata.objects.update_or_create(kind=kind,tmdb_id=tmdb_id,defaults=defaults)


def taste_for(user):
    # Count one title once, not each episode; a multi-genre title contributes to each genre.
    completed=list(Entry.objects.filter(user=user,status='watched').values_list('kind','tmdb_id'))
    keys=set(completed)
    genres=Counter(); languages=Counter(); covered=0
    if keys:
        for item in TitleMetadata.objects.filter(kind__in={k for k,i in keys},tmdb_id__in={i for k,i in keys}).iterator():
            if (item.kind,item.tmdb_id) not in keys: continue
            valid={g for g in item.genres if isinstance(g,str) and g} if isinstance(item.genres,list) else set()
            if valid:
                covered+=1; genres.update(valid)
            if item.language: languages[item.language]+=1
    return {'taste_total':len(keys),'taste_covered':covered,'taste_genres':[{'name':g,'count':n,'percent':round(n*100/covered)} for g,n in sorted(genres.items(),key=lambda r:(-r[1],r[0]))[:6]] if covered else [],'taste_languages':languages.most_common(5)}

MIN_VOTES=5
PRIOR_WEIGHT=10

def chart_rows(kind):
    reviews=Review.objects.filter(kind=kind,user__is_active=True)
    mean=reviews.aggregate(mean=Avg('rating'))['mean']
    if mean is None: return [], []
    groups=list(reviews.values('tmdb_id').annotate(votes=Count('pk'),average=Avg('rating')))
    for row in groups:
        row['score']=(row['votes']*row['average']+PRIOR_WEIGHT*mean)/(row['votes']+PRIOR_WEIGHT)
    ranked=sorted((r for r in groups if r['votes']>=MIN_VOTES),key=lambda r:(-r['score'],-r['votes'],r['tmdb_id']))[:100]
    emerging=sorted((r for r in groups if r['votes']<MIN_VOTES),key=lambda r:(-r['votes'],r['tmdb_id']))[:30]
    ids=[r['tmdb_id'] for r in ranked+emerging]
    metadata={r.tmdb_id:r for r in TitleMetadata.objects.filter(kind=kind,tmdb_id__in=ids)}
    missing=set(ids)-metadata.keys()
    # Legacy catalog fallback. Never include a user's identity or viewing status.
    entries={}
    for e in Entry.objects.filter(kind=kind,tmdb_id__in=missing).order_by('pk').values('tmdb_id','title','poster','year').iterator():
        entries.setdefault(e['tmdb_id'],e)
    for r in ranked+emerging:
        item=metadata.get(r['tmdb_id']); fallback=entries.get(r['tmdb_id']) or tmdb.preview(kind,r['tmdb_id']) or {}
        r.update(kind=kind,title=item.title if item else fallback.get('title') or f'Title #{r["tmdb_id"]}',poster=item.poster if item else fallback.get('poster',''),year=item.year if item else fallback.get('year',''))
    return ranked,emerging
