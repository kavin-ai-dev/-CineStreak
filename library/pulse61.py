"""Public catalog spotlights and privacy-preserving community review trends."""
from datetime import timedelta
from django.core.cache import cache
from django.db.models import Count
from django.utils import timezone
from .models import Review, TitleMetadata


def featured_pick(rows,day,category,select):
    key=f'cs61:daily:{day}:{category}'
    saved=cache.get(key)
    if saved is not None: return saved
    selected=select(rows,day,category)
    if selected is None: return None
    cache.add(key,selected,172800)
    return cache.get(key,selected)


def trend_spotlights(pools):
    return [{**rows[0], 'label':label} for name,label in (
        ('trending-movies','Trending movie · TMDB'),
        ('trending-series','Trending series · TMDB')) if (rows:=pools.get(name))]


def community_trends():
    # Public reviews only. Never use private watchlists or expose voter identities.
    counts=list(Review.objects.filter(user__is_active=True,created_at__gte=timezone.now()-timedelta(days=7))
        .values('kind','tmdb_id').annotate(members=Count('user_id',distinct=True))
        .filter(members__gte=3).order_by('-members','kind','tmdb_id')[:24])
    if not counts: return []
    metadata={(r.kind,r.tmdb_id):r for r in TitleMetadata.objects.filter(tmdb_id__in={r['tmdb_id'] for r in counts},kind__in=['movie','tv'])}
    rows=[]
    for r in counts:
        item=metadata.get((r['kind'],r['tmdb_id']))
        if item: rows.append({**r,'title':item.title,'poster':item.poster,'year':item.year})
    return rows[:6]
