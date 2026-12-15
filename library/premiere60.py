"""Upcoming catalog and private following, with real aggregate community votes."""
from datetime import date, timedelta
from urllib.parse import urlencode
from django.contrib.auth.decorators import login_required
from django.core import signing
from django.core.cache import cache
from django.db import transaction
from django.db.models import Count
from django.http import HttpResponseBadRequest
from django.shortcuts import render, redirect
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST
from . import tmdb
from .daily55 import today
from .models import PremiereInterest

SALT='cinestreak-premiere-60'
VOTES=(('yes','Definitely watching'),('maybe','Waiting for reviews'),('no','Not interested'))

def filters(data):
    kind=data.get('kind','movie'); kind=kind if kind in ('movie','tv') else 'movie'
    language=data.get('language',''); language=language if language in tmdb.LANGUAGES else ''
    country=data.get('country',''); country=country if country in tmdb.COUNTRIES else ''
    order=data.get('order','popular'); order=order if order in ('popular','date','interest') else 'popular'
    try: page=max(1,min(500,int(data.get('page','1'))))
    except ValueError: page=1
    return dict(kind=kind,language=language,country=country,order=order,page=page)

def catalog(f,day):
    kind=f['kind']; prefix='primary_release_date' if kind=='movie' else 'first_air_date'
    params={'language':'en-US','include_adult':'false','page':f['page'],'sort_by':(prefix+'.asc' if f['order']=='date' else 'popularity.desc'),prefix+'.gte':str(day),prefix+'.lte':str(day+timedelta(days=365))}
    if f['language']: params['with_original_language']=f['language']
    if f['country']: params['with_origin_country']=f['country']
    data=tmdb.fetch('discover/'+kind,**params)
    rows=[]; seen=set()
    for raw in data.get('results',[]):
        if not isinstance(raw,dict) or type(raw.get('id')) is not int or not 0<raw['id']<=2147483647 or raw.get('adult') or raw['id'] in seen: continue
        try: release=date.fromisoformat(raw.get('release_date' if kind=='movie' else 'first_air_date',''))
        except (TypeError,ValueError): continue
        if not day<=release<=day+timedelta(days=365): continue
        seen.add(raw['id']); item=tmdb.normalize(raw,kind)
        key=f"tmdb-preview:{kind}:{item['tmdb_id']}"
        if cache.get(key) is None: cache.set(key,item,86400)
        item['release']=release
        item['ballot']=signing.dumps([kind,item['tmdb_id'],item['title'],str(release)],salt=SALT)
        rows.append(item)
    pages=data.get('total_pages',1)
    return rows,min(500,max(1,pages)) if type(pages) is int else 1

def attach_votes(rows,kind,user):
    ids=[r['tmdb_id'] for r in rows]
    qs=PremiereInterest.objects.filter(kind=kind,tmdb_id__in=ids)
    counts={}
    for x in qs.exclude(vote='').values('tmdb_id','vote').annotate(n=Count('pk')):
        counts.setdefault(x['tmdb_id'],{})[x['vote']]=x['n']
    own={x.tmdb_id:x for x in qs.filter(user=user)}
    for row in rows:
        c=counts.get(row['tmdb_id'],{}); total=sum(c.values()); mine=own.get(row['tmdb_id'])
        row.update(total=total,yes_count=c.get('yes',0),poll=[{'value':v,'label':label,'n':c.get(v,0),'percent':round(100*c.get(v,0)/total,1) if total else None} for v,label in VOTES],my_vote=mine.vote if mine else '',following=bool(mine and mine.following))
    return rows

@login_required(login_url='accounts:login')
@require_GET
@never_cache
def premiere(request):
    f=filters(request.GET); rows=[]; error=''; pages=1
    try: rows,pages=catalog(f,today())
    except tmdb.TMDBError as exc: error=str(exc)
    attach_votes(rows,f['kind'],request.user)
    if f['order']=='interest': rows.sort(key=lambda r:(-r['yes_count'],-r['total'],r['release'],r['tmdb_id']))
    following=PremiereInterest.objects.filter(user=request.user,following=True).order_by('release_date','pk')[:100]
    return render(request,'library/premiere60.html',{**f,'rows':rows,'error':error,'following':following,'languages':tmdb.LANGUAGES,'countries':tmdb.COUNTRIES,'query':urlencode(f),'previous':urlencode(dict(f,page=f['page']-1)) if f['page']>1 else '', 'next_page':urlencode(dict(f,page=f['page']+1)) if f['page']<pages else ''})

@login_required(login_url='accounts:login')
@require_POST
def ballot(request):
    try:
        kind,tid,title,release=signing.loads(request.POST.get('ballot',''),salt=SALT,max_age=86400)
        release=date.fromisoformat(release)
        if kind not in ('movie','tv') or type(tid) is not int or not 0<tid<=2147483647 or not isinstance(title,str) or not title or len(title)>300: raise ValueError
    except (signing.BadSignature,ValueError,TypeError): return HttpResponseBadRequest('Refresh Premiere and try again.')
    action=request.POST.get('action','')
    if action not in ('yes','maybe','no','clear','follow','unfollow'): return HttpResponseBadRequest('Invalid action.')
    defaults={'title':title,'release_date':release}
    if action in ('yes','maybe','no','clear'): defaults['vote']='' if action=='clear' else action
    else: defaults['following']=action=='follow'
    PremiereInterest.objects.update_or_create(user=request.user,kind=kind,tmdb_id=tid,defaults=defaults)
    # Always redirect to our own route, never to user-supplied URLs.
    return redirect(reverse('library:premiere')+'?'+urlencode(filters(request.POST)))

@login_required(login_url='accounts:login')
@require_POST
def unfollow(request,pk):
    PremiereInterest.objects.filter(pk=pk,user=request.user).update(following=False)
    return redirect('library:premiere')
