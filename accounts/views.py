from django.contrib.auth import login
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from .forms import RegisterForm, ProfileForm
from .models import Profile
from .streaks import activity_for


@never_cache
@require_http_methods(['GET', 'POST'])
def register(request):
    if request.user.is_authenticated:
        return redirect('accounts:dashboard')
    if not getattr(settings,'CINESTREAK_OPEN_REGISTRATION',True):
        return render(request, 'accounts/registration_closed99.html', status=403)
    if getattr(settings,'CINESTREAK_CODE_SIGNUP',False):
        from .codes997 import signup
        return signup(request)
    if getattr(settings,'CINESTREAK_REQUIRE_VERIFIED_SIGNUP',False):
        from .signup995 import signup
        return signup(request)
    form = RegisterForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            user = form.save()
            Profile.objects.create(user=user)
        login(request, user)
        return redirect('accounts:dashboard')
    return render(request, 'accounts/register.html', {'form': form})


@never_cache
@login_required(login_url='accounts:login')
def dashboard(request):
    profile, _ = Profile.objects.get_or_create(user=request.user)
    from library.models import Entry, EpisodeLog
    from library import tmdb
    entries = Entry.objects.filter(user=request.user)
    from .watching92 import selected_entry, watching_rows
    watching = selected_entry(request.user, profile)
    active_rows = watching_rows(request.user)
    backdrop = ''
    if watching:
        preview = tmdb.preview(watching.kind, watching.tmdb_id) or {}
        backdrop = preview.get('backdrop') or watching.poster
    movies = entries.filter(kind='movie', status='watched').count()
    series = entries.filter(kind='tv', status='watched').count()
    episodes = EpisodeLog.objects.filter(entry__user=request.user).count()
    from .community56 import extras
    from library.identity import taste_for
    from library.models import Review
    return render(request, 'accounts/dashboard.html', {'profile': profile, 'watching':watching, 'active_rows':active_rows, 'profile_backdrop':backdrop, 'movie_count':movies,'series_count':series,'episode_count':episodes,'watchlist_count':entries.filter(status='planned').count(), 'activity': activity_for(request.user),'review_count':Review.objects.filter(user=request.user).count(),**taste_for(request.user),**extras(request.user,request.user,True)})


@never_cache
@login_required(login_url='accounts:login')
@require_http_methods(['GET', 'POST'])
def edit_profile(request):
    profile, _ = Profile.objects.get_or_create(user=request.user)
    form = ProfileForm(request.POST if request.method == 'POST' else None, instance=profile)
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('accounts:dashboard')
    return render(request, 'accounts/edit.html', {'form': form})


@never_cache
@login_required(login_url='accounts:login')
def settings_page(request):
    return render(request, 'accounts/settings.html')
