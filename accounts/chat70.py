"""Private, text-only conversations between accepted connections."""
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Max
from django.http import Http404, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods
from .models import CinemaMessage
from .social import connections


def accepted_connections(user):
    return connections(user).filter(accepted=True, low__is_active=True, high__is_active=True)


@login_required(login_url='accounts:login')
@never_cache
@require_GET
def inbox(request):
    pairs = accepted_connections(request.user).select_related('low','high').annotate(last_message=Max('chat_messages__created_at')).order_by('-last_message','-pk')
    page = Paginator(pairs, 30).get_page(request.GET.get('page'))
    rows = [{'pair':pair, 'other':pair.high if pair.low_id == request.user.pk else pair.low} for pair in page]
    return render(request, 'accounts/chat70_inbox.html', {'page':page,'rows':rows})


@login_required(login_url='accounts:login')
@never_cache
@require_http_methods(['GET','POST'])
def thread(request, pk):
    # Authorization is checked on every read and every write, not just in the UI.
    if request.method == 'POST':
        body = request.POST.get('body','').strip()
        if not body or len(body) > 1000:
            return HttpResponseBadRequest('Enter a message of 1–1000 characters.')
        with transaction.atomic():
            pair = get_object_or_404(accepted_connections(request.user).select_for_update(), pk=pk)
            CinemaMessage.objects.create(friendship=pair, sender=request.user, body=body)
        return redirect('accounts:chat_thread', pk=pk)
    pair = get_object_or_404(accepted_connections(request.user).select_related('low','high'), pk=pk)
    other = pair.high if pair.low_id == request.user.pk else pair.low
    page = Paginator(pair.chat_messages.select_related('sender'), 40).get_page(request.GET.get('page'))
    return render(request,'accounts/chat70_thread.html',{'pair':pair,'other':other,'page':page,'chat_rows':list(reversed(list(page)))})
