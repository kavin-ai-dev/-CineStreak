"""Mutual connections and explicit viewing-history sharing. No upstream API calls."""
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.http import Http404, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST
from .models import Friendship, SocialPrivacy, SocialNotice
from .safety90 import blocked_ids


def connections(user):
    hidden=blocked_ids(user)
    return Friendship.objects.filter(Q(low=user) | Q(high=user)).exclude(Q(low_id__in=hidden)|Q(high_id__in=hidden))


def friend_ids(user):
    # Only accepted, active users; a request alone never grants access.
    qs = connections(user).filter(accepted=True, low__is_active=True, high__is_active=True)
    return list(qs.filter(low=user).values_list('high_id',flat=True)) + list(qs.filter(high=user).values_list('low_id',flat=True))


def shared_entries(user, kind, tmdb_id):
    from library.models import Entry
    return Entry.objects.filter(user_id__in=friend_ids(user), user__social_privacy__share_viewing=True,
        kind=kind, tmdb_id=tmdb_id, status__in=['watched','watching']).select_related('user').order_by('-updated')[:30]


def _pair(user, other):
    if user.pk == other.pk: raise Http404
    return dict(zip(('low_id','high_id'),sorted((user.pk,other.pk))))


@login_required(login_url='accounts:login')
@never_cache
@require_GET
def circle(request):
    q=request.GET.get('q','').strip()[:150]
    matches=[]
    relationships=connections(request.user).select_related('low','high').filter(low__is_active=True,high__is_active=True)
    rows=[]
    for row in relationships:
        other=row.high if row.low_id==request.user.pk else row.low
        rows.append({'person':other,'accepted':row.accepted,'incoming':row.requester_id!=request.user.pk})
    if q:
        found=get_user_model().objects.filter(is_active=True,username__icontains=q).exclude(pk=request.user.pk).exclude(pk__in=blocked_ids(request.user)).order_by('username')[:30]
        existing={r['person'].pk:r for r in rows}
        matches=[{'person':u,'connected':u.pk in existing} for u in found]
    privacy=SocialPrivacy.objects.filter(user=request.user).first()
    return render(request,'accounts/circle.html',{'q':q,'matches':matches,'rows':rows,'share_viewing':bool(privacy and privacy.share_viewing),'share_identity':bool(privacy and privacy.share_identity)})


@login_required(login_url='accounts:login')
@require_POST
@transaction.atomic
def relationship(request, pk):
    other=get_object_or_404(get_user_model(),pk=pk,is_active=True)
    if other.pk in blocked_ids(request.user): raise Http404
    pair=_pair(request.user,other)
    action=request.POST.get('action')
    if action=='request':
        row,created=Friendship.objects.get_or_create(**pair,defaults={'requester':request.user})
        if created: SocialNotice.objects.create(recipient=other,actor=request.user,event='request')
    elif action=='accept':
        # Only the recipient may accept an outstanding request.
        changed=Friendship.objects.filter(**pair,requester=other,accepted=False).update(accepted=True)
        if changed: SocialNotice.objects.create(recipient=other,actor=request.user,event='accepted')
        else: return HttpResponseBadRequest('No incoming request to accept.')
    elif action=='remove':
        Friendship.objects.filter(**pair).delete()
    else: return HttpResponseBadRequest('Unknown connection action.')
    return redirect('accounts:people' if request.POST.get('return_to')=='people' else 'accounts:circle')


@login_required(login_url='accounts:login')
@require_POST
def privacy(request):
    SocialPrivacy.objects.update_or_create(user=request.user,defaults={'share_viewing':request.POST.get('share_viewing')=='on','share_identity':request.POST.get('share_identity')=='on'})
    return redirect('accounts:circle')


@login_required(login_url='accounts:login')
@never_cache
@require_GET
def member(request, pk):
    from library.models import Entry
    other=get_object_or_404(get_user_model(),pk=pk,is_active=True)
    if other.pk not in friend_ids(request.user): raise Http404
    from library.models import EpisodeLog, Review
    from library.identity import taste_for
    from library import tmdb
    from .models import Profile
    from .streaks import activity_for
    preferences=SocialPrivacy.objects.filter(user=other).first()
    share=bool(preferences and preferences.share_viewing)
    identity=bool(preferences and preferences.share_identity)
    context={'member':other,'share':share,'identity':identity}
    if identity:
        context['profile']=Profile.objects.filter(user=other).first()
        context['review_count']=Review.objects.filter(user=other).count()
    if share:
        entries=Entry.objects.filter(user=other,status__in=['watching','watched'])
        context['entries']=entries[:30]
        watching=entries.filter(status='watching').first()
        context['watching']=watching
        if watching: context['profile_backdrop']=(tmdb.preview(watching.kind,watching.tmdb_id) or {}).get('backdrop') or watching.poster
        if identity:
            context.update(movie_count=entries.filter(kind='movie',status='watched').count(),series_count=entries.filter(kind='tv',status='watched').count(),episode_count=EpisodeLog.objects.filter(entry__user=other).count(),activity=activity_for(other))
            context.update(taste_for(other))
    from .community56 import extras
    context.update(extras(request.user,other,identity))
    return render(request,'accounts/member.html',context)


@login_required(login_url='accounts:login')
@never_cache
@require_GET
def inbox(request):
    qs=SocialNotice.objects.filter(recipient=request.user).exclude(actor_id__in=blocked_ids(request.user)).select_related('actor')
    return render(request,'accounts/inbox.html',{'page':Paginator(qs,25).get_page(request.GET.get('page')),'unread':qs.filter(read=False).count()})


@login_required(login_url='accounts:login')
@require_POST
def read_inbox(request):
    SocialNotice.objects.filter(recipient=request.user,read=False).update(read=True)
    return redirect('accounts:inbox')
