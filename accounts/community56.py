from django import forms
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q, Count, Exists, OuterRef
from django.http import Http404, HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST, require_http_methods
from library.models import Entry
from .models import ProfileShowcase, CinemaPost, PostLike, PostComment, PostReport, SocialPrivacy
from .social import friend_ids
from .safety90 import blocked_ids
from .avatar56 import clean_avatar
from .network57 import favourite_titles, title_key

class ShowcaseForm(forms.Form):
    avatar = forms.FileField(required=False, help_text='JPEG, PNG or WebP, maximum 5 MB. Centre-cropped automatically.')
    remove_avatar = forms.BooleanField(required=False)
    favorites = forms.ModelMultipleChoiceField(queryset=Entry.objects.none(), required=False, help_text='Choose up to four titles from your journey. Hold Ctrl to select multiple on desktop.')
    share_watchlist = forms.BooleanField(required=False, label='Share my watchlist with accepted friends')
    def __init__(self, user, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.user=user
        self.fields['favorites'].queryset=Entry.objects.filter(user=user).order_by('title')
        self.fields['favorites'].label_from_instance=lambda obj: obj.title
    def clean_favorites(self):
        favorites=self.cleaned_data['favorites']
        showcase=ProfileShowcase.objects.filter(user=self.user).first()
        keys={title_key(e) for e in favorites}
        if showcase: keys.update(title_key(e) for e in showcase.catalog_favorites.all())
        if len(keys)>4: raise forms.ValidationError('Choose at most four total favourites, including titles added with the heart button.')
        return favorites
    def clean_avatar(self):
        file=self.cleaned_data['avatar']
        if file:
            try: return clean_avatar(file)
            except ValueError as exc: raise forms.ValidationError(str(exc)) from exc
        return None

class CinemaPostForm(forms.ModelForm):
    class Meta:
        model=CinemaPost
        fields=['body','title','friends_only','spoiler']
        labels={'body':'Your cinema experience','title':'Attach a title (optional)','friends_only':'Share with accepted friends','spoiler':'Contains spoilers'}
        widgets={'body':forms.Textarea(attrs={'rows':4,'placeholder':'What stayed with you after the credits?'})}
    def __init__(self,user,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.fields['title'].queryset=Entry.objects.filter(user=user).order_by('title')
        self.fields['title'].label_from_instance=lambda obj: obj.title


def visible_posts(user):
    return CinemaPost.objects.filter(Q(author=user)|Q(author_id__in=friend_ids(user),friends_only=True),author__is_active=True,moderation_hidden=False)


def post_rows(qs,user):
    return qs.select_related('author','title').annotate(like_count=Count('likes',distinct=True), liked=Exists(PostLike.objects.filter(post_id=OuterRef('pk'),user=user)))


def extras(viewer, owner, identity):
    own=viewer.pk==owner.pk
    obj=ProfileShowcase.objects.filter(user=owner).first()
    can_see=own or identity
    return {'show_avatar':bool(obj and obj.avatar and can_see),
            'avatar_owner':owner,'showcase_titles':favourite_titles(obj)[:4] if obj and can_see else [],
            'show_watchlist':bool(own or (obj and obj.share_watchlist)),
            'showcase_watchlist':Entry.objects.filter(user=owner,status='planned')[:24] if own or (obj and obj.share_watchlist) else [],
            'showcase_posts':post_rows(visible_posts(viewer).filter(author=owner),viewer).order_by('-pinned','-created_at','-pk')[:8]}

@login_required(login_url='accounts:login')
@never_cache
@require_http_methods(['GET','POST'])
@transaction.atomic
def edit_showcase(request):
    obj,_=ProfileShowcase.objects.select_for_update().get_or_create(user=request.user)
    form=ShowcaseForm(request.user,request.POST if request.method=='POST' else None, request.FILES if request.method=='POST' else None,initial={'favorites':obj.favorites.all(),'share_watchlist':obj.share_watchlist})
    if request.method=='POST' and form.is_valid():
        with transaction.atomic():
            if form.cleaned_data['remove_avatar']: obj.avatar=b''
            elif form.cleaned_data['avatar']: obj.avatar=form.cleaned_data['avatar']
            obj.share_watchlist=form.cleaned_data['share_watchlist']; obj.save(); obj.favorites.set(form.cleaned_data['favorites'])
        return redirect('accounts:dashboard')
    return render(request,'accounts/showcase56_edit.html',{'form':form,'has_avatar':bool(obj.avatar),'direct_favorites':obj.catalog_favorites.order_by('title')})

@login_required(login_url='accounts:login')
@never_cache
@require_GET
def avatar(request,pk):
    if pk!=request.user.pk and (pk not in friend_ids(request.user) or not SocialPrivacy.objects.filter(user_id=pk,share_identity=True).exists()): raise Http404
    obj=get_object_or_404(ProfileShowcase,user_id=pk,user__is_active=True)
    if not obj.avatar: raise Http404
    r=HttpResponse(bytes(obj.avatar),content_type='image/jpeg'); r['X-Content-Type-Options']='nosniff'; return r

@login_required(login_url='accounts:login')
@never_cache
@require_http_methods(['GET','POST'])
def feed(request):
    form=CinemaPostForm(request.user,request.POST if request.method=='POST' else None)
    if request.method=='POST' and form.is_valid():
        post=form.save(commit=False); post.author=request.user; post.save(); return redirect('accounts:community')
    from django.core.paginator import Paginator
    page=Paginator(post_rows(visible_posts(request.user),request.user).order_by('-created_at','-pk'),20).get_page(request.GET.get('page'))
    return render(request,'accounts/community56.html',{'form':form,'page':page})

@login_required(login_url='accounts:login')
@never_cache
@require_GET
def discussion(request,pk):
    post=get_object_or_404(post_rows(visible_posts(request.user),request.user),pk=pk)
    # Comments shared only with their author and the post author's accepted circle.
    # The post itself must still be visible to this viewer.
    allowed=[post.author_id]+friend_ids(post.author)
    comments=post.comments.filter(author_id__in=allowed,author__is_active=True).exclude(author_id__in=blocked_ids(request.user)).select_related('author')
    from django.core.paginator import Paginator
    page=Paginator(comments,30).get_page(request.GET.get('page'))
    return render(request,'accounts/discussion56.html',{'post':post,'page':page})

@login_required(login_url='accounts:login')
@require_POST
@transaction.atomic
def post_action(request,pk):
    post=get_object_or_404(visible_posts(request.user),pk=pk)
    action=request.POST.get('action'); own=post.author_id==request.user.pk
    if action in ('pin','unpin','delete','private','share') and not own: raise Http404
    if action=='delete': post.delete(); return redirect('accounts:community')
    if action=='pin':
        CinemaPost.objects.filter(author=request.user,pinned=True).update(pinned=False); post.pinned=True; post.save(update_fields=['pinned'])
    elif action=='unpin': post.pinned=False; post.save(update_fields=['pinned'])
    elif action in ('private','share'): post.friends_only=action=='share'; post.save(update_fields=['friends_only'])
    elif action=='like': PostLike.objects.get_or_create(post=post,user=request.user)
    elif action=='unlike': PostLike.objects.filter(post=post,user=request.user).delete()
    elif action=='comment':
        body=request.POST.get('body','').strip()
        if not body or len(body)>500: return HttpResponseBadRequest('Comment must contain 1–500 characters.')
        PostComment.objects.create(post=post,author=request.user,body=body)
    elif action=='report' and not own:
        reason=request.POST.get('reason','').strip()
        if not reason or len(reason)>300: return HttpResponseBadRequest('Report must contain 1–300 characters.')
        PostReport.objects.get_or_create(post=post,reporter=request.user,defaults={'reason':reason})
        return render(request,'accounts/report56.html')
    else: return HttpResponseBadRequest('Unknown action.')
    return redirect('accounts:discussion',pk=pk)
