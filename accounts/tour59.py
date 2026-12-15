from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.views.decorators.cache import never_cache
from .models import Profile

@login_required(login_url='accounts:login')
@require_POST
@never_cache
def finish(request):
    Profile.objects.update_or_create(user=request.user,defaults={'tour_completed':True})
    return JsonResponse({'ok':True})
