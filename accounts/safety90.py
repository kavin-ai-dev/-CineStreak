"""Mutual visibility restrictions; blocks preserve existing conversation records."""
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import Http404, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST
from django.core.paginator import Paginator
from .models import UserBlock


def blocked_ids(user):
    if not user.is_authenticated: return []
    pairs = UserBlock.objects.filter(Q(blocker_id=user.pk)|Q(blocked_id=user.pk)).values_list('blocker_id','blocked_id')
    return list({b if a == user.pk else a for a,b in pairs})

@login_required(login_url='accounts:login')
@never_cache
@require_GET
def blocks(request):
    rows = UserBlock.objects.filter(blocker=request.user).select_related('blocked').order_by('-created_at','-pk')
    return render(request,'accounts/safety90.html',{'page':Paginator(rows,30).get_page(request.GET.get('page'))})

@login_required(login_url='accounts:login')
@require_POST
def block_action(request,pk):
    if pk == request.user.pk: raise Http404
    action = request.POST.get('action')
    if action == 'block':
        other = get_object_or_404(get_user_model(),pk=pk,is_active=True)
        UserBlock.objects.get_or_create(blocker=request.user,blocked=other)
    elif action == 'unblock':
        UserBlock.objects.filter(blocker=request.user,blocked_id=pk).delete()
    else: return HttpResponseBadRequest('Unknown safety action.')
    return redirect('accounts:blocks')
