"""Explicit friends-only watch plans. Check-ins never modify personal watch history."""
from datetime import date, timedelta
from zoneinfo import ZoneInfo
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Q
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST
from .chat70 import accepted_connections
from .models import WatchPlan, WatchCheckin


def today_ist():
    return timezone.localdate(timezone=ZoneInfo('Asia/Kolkata'))


def streak_for(days, today):
    days = set(days)
    cursor = today if today in days else today - timedelta(days=1)
    count = 0
    while cursor in days:
        count += 1
        cursor -= timedelta(days=1)
    return count


@login_required(login_url='accounts:login')
@never_cache
@require_http_methods(['GET','POST'])
def plans(request, pk):
    if request.method == 'POST':
        with transaction.atomic():
            pair = get_object_or_404(accepted_connections(request.user).select_for_update(),pk=pk)
            title = request.POST.get('title','').strip()
            mode = request.POST.get('mode','')
            if not title or len(title)>150 or mode not in ('duo','theatre'):
                return HttpResponseBadRequest('Enter a title and choose a plan type.')
            day = None
            if mode == 'theatre':
                try: day = date.fromisoformat(request.POST.get('date',''))
                except ValueError: return HttpResponseBadRequest('Choose a valid outing date.')
                if not today_ist() <= day <= today_ist()+timedelta(days=365):
                    return HttpResponseBadRequest('Choose an outing date within the next year.')
            if pair.watch_plans.count() >= 50:
                return HttpResponseBadRequest('Remove an old plan before creating another (limit 50 per connection).')
            WatchPlan.objects.create(friendship=pair,creator=request.user,title=title,mode=mode,date=day)
        return redirect('accounts:watch_plans',pk=pk)
    pair = get_object_or_404(accepted_connections(request.user).select_related('low','high'),pk=pk)
    other = pair.high if pair.low_id==request.user.pk else pair.low
    today = today_ist()
    page = Paginator(pair.watch_plans.select_related('creator'),10).get_page(request.GET.get('page'))
    rows=[]
    for plan in page:
        checks=plan.checkins.filter(user_id__in=(pair.low_id,pair.high_id),day__lte=today)
        both=checks.order_by().values('day').annotate(n=Count('user_id',distinct=True)).filter(n=2).values_list('day',flat=True)
        rows.append({'plan':plan,'mine':checks.filter(user=request.user,day=today).exists(),
            'theirs':checks.filter(user=other,day=today).exists(), 'my_count':checks.filter(user=request.user).count(),
            'their_count':checks.filter(user=other).count(),'streak':streak_for(both,today)})
    return render(request,'accounts/watch71.html',{'pair':pair,'other':other,'rows':rows,'page':page,'today':today})


@login_required(login_url='accounts:login')
@never_cache
@require_POST
@transaction.atomic
def action(request, pk):
    pairs=accepted_connections(request.user).select_for_update()
    plan=get_object_or_404(WatchPlan.objects.select_for_update(),pk=pk,friendship__in=pairs)
    # Recheck and lock the connection independently before changing a plan.
    pair=get_object_or_404(pairs,pk=plan.friendship_id)
    act=request.POST.get('action')
    if act=='accept' and not plan.accepted and plan.creator_id!=request.user.pk:
        if plan.mode=='theatre' and (not plan.date or plan.date<today_ist()):
            return HttpResponseBadRequest('This outing date has passed.')
        plan.accepted=True;plan.save(update_fields=['accepted'])
    elif act=='remove':
        plan.delete()
    elif act in ('checkin','undo') and plan.accepted and plan.mode=='duo':
        if act=='checkin': WatchCheckin.objects.get_or_create(plan=plan,user=request.user,day=today_ist())
        else: WatchCheckin.objects.filter(plan=plan,user=request.user,day=today_ist()).delete()
    else:
        return HttpResponseBadRequest('This action is not available.')
    return redirect('accounts:watch_plans',pk=pair.pk)
