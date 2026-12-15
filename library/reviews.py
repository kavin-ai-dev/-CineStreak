"""Explicitly published community reviews, independent of private viewing records."""
from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count
from django.http import Http404
from django.shortcuts import redirect
from django.urls import reverse
from django.views.decorators.http import require_POST
from .models import Entry, Review
from . import tmdb
from accounts.safety90 import blocked_ids

class ReviewForm(forms.Form):
    rating = forms.TypedChoiceField(coerce=int, choices=[(n, f'{n} / 5') for n in range(5,0,-1)])
    body = forms.CharField(label='Your review (optional)', max_length=1500, required=False, widget=forms.Textarea(attrs={'rows':4,'placeholder':'What did you think?'}))
    spoiler = forms.BooleanField(label='Contains spoilers',required=False)
    publish = forms.BooleanField(label='Publish my username, rating and review to signed-in CineStreak members.')

SORTS = {'recent':('-updated_at','-pk'),'high':('-rating','-updated_at','-pk'),'low':('rating','-updated_at','-pk')}

def review_context(request, kind, tmdb_id):
    qs=Review.objects.filter(kind=kind,tmdb_id=tmdb_id)
    own=qs.filter(user=request.user).first()
    counts={row['rating']:row['n'] for row in qs.values('rating').annotate(n=Count('pk'))}
    total=sum(counts.values())
    sort=request.GET.get('review_sort','recent')
    if sort not in SORTS: sort='recent'
    page=Paginator(qs.exclude(user_id__in=blocked_ids(request.user)).select_related('user').order_by(*SORTS[sort]),10).get_page(request.GET.get('review_page',1))
    return {'review_form':ReviewForm(initial={'rating':own.rating,'body':own.body,'spoiler':own.spoiler} if own else {'rating':5}),
            'own_review':own,'review_page':page,'review_sort':sort,'review_total':total,
            'review_average':sum(n*k for k,n in counts.items())/total if total else None,
            'review_distribution':[{'rating':k,'count':counts.get(k,0),'percent':round(counts.get(k,0)*100/total) if total else 0} for k in range(5,0,-1)]}

def _valid(kind,tmdb_id):
    if kind not in Entry.Kind.values or not 0<tmdb_id<=2147483647: raise Http404

def _back(kind,tmdb_id):
    return redirect(reverse('library:detail',args=[kind,tmdb_id])+'#reviews')

@login_required(login_url='accounts:login')
@require_POST
def save_review(request,kind,tmdb_id):
    _valid(kind,tmdb_id)
    form=ReviewForm(request.POST)
    if not form.is_valid():
        for errors in form.errors.values():
            for error in errors: messages.error(request,error)
        return _back(kind,tmdb_id)
    # A saved title or an existing review already establishes the title identity.
    entry=Entry.objects.filter(user=request.user,kind=kind,tmdb_id=tmdb_id).first()
    title=tmdb.preview(kind,tmdb_id)
    if not entry and not Review.objects.filter(user=request.user,kind=kind,tmdb_id=tmdb_id).exists():
        try: title=tmdb.details(kind,tmdb_id)
        except tmdb.TMDBError:
            messages.error(request,'Could not verify this title. Your review was not saved; please retry.')
            return _back(kind,tmdb_id)
    from .identity import remember
    if not title and entry: title={'title':entry.title,'poster':entry.poster,'year':entry.year}
    remember(kind,tmdb_id,title)
    Review.objects.update_or_create(user=request.user,kind=kind,tmdb_id=tmdb_id,defaults={k:form.cleaned_data[k] for k in ('rating','body','spoiler')})
    messages.success(request,'Your community review is published.')
    return _back(kind,tmdb_id)

@login_required(login_url='accounts:login')
@require_POST
def delete_review(request,kind,tmdb_id):
    _valid(kind,tmdb_id)
    Review.objects.filter(user=request.user,kind=kind,tmdb_id=tmdb_id).delete()
    messages.success(request,'Your review has been removed.')
    return _back(kind,tmdb_id)
