"""Owner-only active series, with optional persistent profile artwork choice."""
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Max
from django.http import Http404, HttpResponseBadRequest
from django.shortcuts import redirect
from django.views.decorators.http import require_POST
from .models import Profile
from library.models import Entry, EpisodeLog
from library import tmdb


def active_entries(user):
    return Entry.objects.filter(user=user,kind='tv',status='watching').order_by('-updated','-pk')


def selected_entry(user, profile=None):
    if profile is None: profile=Profile.objects.filter(user=user).first()
    entries=active_entries(user)
    chosen=entries.filter(pk=profile.art_entry_id).first() if profile and profile.art_entry_id else None
    return chosen or entries.first()


def watching_rows(user):
    # No external requests: progress is private and based on the user's logs.
    entries=list(active_entries(user))
    groups={}
    for row in EpisodeLog.objects.filter(entry__in=entries).values('entry_id','season').annotate(count=Count('pk'),highest=Max('episode')).order_by('entry_id','-season'):
        groups.setdefault(row['entry_id'],[]).append(row)
    rows=[]
    for entry in entries:
        logs=groups.get(entry.pk,[])
        last={'season':logs[0]['season'],'episode':logs[0]['highest']} if logs else None
        meta=tmdb.preview('tv',entry.tmdb_id) or {}
        expected={s['season_number']:s.get('episode_count') for s in meta.get('seasons',[]) if type(s.get('season_number')) is int}
        season=last['season'] if last else min(expected,default=None)
        count=next((log['count'] for log in logs if log['season']==season),0)
        total=expected.get(season)
        if type(total) is not int or total<=0 or count>total: total=None
        rows.append({'entry':entry,'logged':sum(log['count'] for log in logs),'last':last,'season':season,
                     'season_logged':count,'season_total':total,'percent':round(100*count/total) if total else None})
    return rows


@login_required(login_url='accounts:login')
@require_POST
def choose_art(request):
    value=request.POST.get('entry','')
    if value=='auto': chosen=None
    else:
        try: pk=int(value)
        except (ValueError,TypeError): return HttpResponseBadRequest('Invalid selection.')
        if not 0 < pk <= 9223372036854775807: raise Http404
        chosen=active_entries(request.user).filter(pk=pk).first()
        if chosen is None: raise Http404
    profile,_=Profile.objects.get_or_create(user=request.user)
    profile.art_entry=chosen
    profile.save(update_fields=['art_entry'])
    return redirect('accounts:dashboard')
