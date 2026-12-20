from django.shortcuts import render
from django.views.decorators.cache import never_cache


@never_cache
def home(request):
    if not request.user.is_authenticated:
        return render(request, 'core/home.html')
    from accounts.streaks import activity_for
    from accounts.models import OfflineRecoveryCodes
    from library.models import Entry

    entries = Entry.objects.filter(user=request.user)
    can_manage_codes = not (request.user.is_staff or request.user.is_superuser)
    return render(request, 'core/member_home998.html', {
        'activity': activity_for(request.user),
        'recent_entries': list(entries.order_by('-updated')[:4]),
        'can_manage_codes': can_manage_codes,
        'has_codes': can_manage_codes and OfflineRecoveryCodes.objects.filter(user=request.user).exists(),
    })
