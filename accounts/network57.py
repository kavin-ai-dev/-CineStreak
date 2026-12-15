"""Opt-in member discovery and independent catalogue favourites."""
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q, Exists, OuterRef
from django.http import Http404, HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST
from library.models import Entry, TitleMetadata
from library import tmdb
from library.identity import remember
from .models import ProfileShowcase, SocialPrivacy
from .social import connections
from .safety90 import blocked_ids


def title_key(item):
    return item.kind, item.tmdb_id


def favourite_titles(showcase):
    if not showcase:
        return []
    items = {title_key(e): e for e in showcase.favorites.filter(user_id=showcase.user_id)}
    items.update({title_key(e): e for e in showcase.catalog_favorites.all()})
    return sorted(items.values(), key=lambda e: (e.title.casefold(), e.kind, e.tmdb_id))


def favourite_context(user, kind, tmdb_id):
    showcase = ProfileShowcase.objects.filter(user=user).first()
    titles = favourite_titles(showcase)
    return {'is_favourite': any(title_key(e) == (kind, tmdb_id) for e in titles), 'favourite_count': len(titles)}


@login_required(login_url='accounts:login')
@require_POST
def favourite(request, kind, tmdb_id):
    if kind not in Entry.Kind.values or not 0 < tmdb_id <= 2147483647:
        raise Http404
    action = request.POST.get('action')
    if action not in ('add', 'remove'):
        return HttpResponseBadRequest('Unknown favourite action.')
    # Use the catalogue already validated by the full detail page. A quick preview
    # might not yet have populated it, so verify through TMDB when needed.
    metadata = TitleMetadata.objects.filter(kind=kind, tmdb_id=tmdb_id).first()
    if action == 'add' and metadata is None:
        try:
            data = tmdb.details(kind, tmdb_id)
        except tmdb.TMDBError as exc:
            messages.error(request, str(exc))
            return redirect('library:detail', kind=kind, tmdb_id=tmdb_id)
        remember(kind, tmdb_id, data)
        metadata = get_object_or_404(TitleMetadata, kind=kind, tmdb_id=tmdb_id)
    with transaction.atomic():
        showcase, _ = ProfileShowcase.objects.select_for_update().get_or_create(user=request.user)
        if action == 'remove':
            showcase.favorites.remove(*showcase.favorites.filter(user=request.user, kind=kind, tmdb_id=tmdb_id))
            showcase.catalog_favorites.remove(*showcase.catalog_favorites.filter(kind=kind, tmdb_id=tmdb_id))
            messages.success(request, 'Removed from your favourites.')
        else:
            titles = favourite_titles(showcase)
            if any(title_key(e) == (kind, tmdb_id) for e in titles):
                messages.info(request, 'Already in your favourites.')
            elif len(titles) >= 4:
                messages.error(request, 'Your four favourite slots are full. Remove one from My space first.')
            else:
                showcase.catalog_favorites.add(metadata)
                messages.success(request, 'Added to your favourites. Your viewing journey is unchanged.')
    if request.POST.get('return_to') == 'showcase':
        return redirect('accounts:showcase')
    return redirect('library:detail', kind=kind, tmdb_id=tmdb_id)


@login_required(login_url='accounts:login')
@never_cache
@require_GET
def people(request):
    query = request.GET.get('q', '').strip()[:120]
    mode = request.GET.get('mode', 'discover')
    if mode not in ('discover', 'all'):
        mode = 'discover'
    relations = connections(request.user).filter(low__is_active=True, high__is_active=True).select_related('low', 'high')
    states = {}
    for row in relations:
        other = row.high if row.low_id == request.user.pk else row.low
        states[other.pk] = 'connected' if row.accepted else ('incoming' if row.requester_id != request.user.pk else 'pending')
    # Never select avatar blobs into the directory listing. A gated endpoint serves them.
    photo = ProfileShowcase.objects.filter(user_id=OuterRef('pk')).exclude(avatar=b'')
    qs = get_user_model().objects.filter(is_active=True, social_privacy__discoverable=True).exclude(pk=request.user.pk).exclude(pk__in=blocked_ids(request.user))
    if mode == 'discover' and not query:
        qs = qs.exclude(pk__in=states)
    if query:
        qs = qs.filter(Q(username__icontains=query) | Q(cinema_profile__display_name__icontains=query))
    qs = qs.select_related('cinema_profile').annotate(has_photo=Exists(photo)).order_by('username', 'pk')
    page = Paginator(qs, 12).get_page(request.GET.get('page'))
    rows = [{'person': person, 'state': states.get(person.pk, 'new')} for person in page]
    return render(request, 'accounts/people57.html', {'rows':rows, 'page':page, 'q':query, 'mode':mode,
        'discoverable':SocialPrivacy.objects.filter(user=request.user,discoverable=True).exists(),
        'friend_count':sum(s=='connected' for s in states.values()), 'incoming_count':sum(s=='incoming' for s in states.values()),
        'pending_count':sum(s=='pending' for s in states.values())})


@login_required(login_url='accounts:login')
@require_POST
def directory_privacy(request):
    SocialPrivacy.objects.update_or_create(user=request.user, defaults={'discoverable':request.POST.get('discoverable')=='on'})
    return redirect('accounts:people')


@login_required(login_url='accounts:login')
@never_cache
@require_GET
def directory_avatar(request, pk):
    if pk in blocked_ids(request.user): raise Http404
    obj = get_object_or_404(ProfileShowcase, user_id=pk, user__is_active=True, user__social_privacy__discoverable=True)
    if not obj.avatar:
        raise Http404
    response = HttpResponse(bytes(obj.avatar), content_type='image/jpeg')
    response['X-Content-Type-Options'] = 'nosniff'
    return response
