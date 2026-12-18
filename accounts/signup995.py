"""Opt-in public signup: verify ownership before creating an account."""
import secrets
from copy import deepcopy
from datetime import timedelta
from django import forms
from django.conf import settings
from django.contrib.auth import login
from django.db import IntegrityError, transaction
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.crypto import constant_time_compare
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_http_methods
from . import mail993
from .forms import RegisterForm
from .models import Profile, SignupChallenge, VerifiedRecoveryEmail
from .recovery993 import EmailForm, CodeForm, binding, global_allowed, mac


class SignupForm(RegisterForm):
    email = deepcopy(EmailForm.base_fields['email'])
    code = deepcopy(CodeForm.base_fields['code'])
    agree = forms.BooleanField(label='I have read and agree to the beta rules and privacy notice.')

    def clean_email(self):
        return self.cleaned_data['email'].strip().lower()


def available():
    return (getattr(settings, 'CINESTREAK_OPEN_REGISTRATION', False) and
            getattr(settings, 'CINESTREAK_REQUIRE_VERIFIED_SIGNUP', False) and
            bool(getattr(settings, 'CINESTREAK_SUPPORT_EMAIL', '')) and mail993.enabled())


def issue(email, bound):
    now = timezone.now()
    key = mac('signup-email', email)
    with transaction.atomic():
        # Serialize issuance globally before acquiring any per-address row lock.
        if not global_allowed('signup_requests', 120):
            return False
        SignupChallenge.objects.filter(expires_at__lt=now-timedelta(days=1)).delete()
        if VerifiedRecoveryEmail.objects.filter(email=email).exists():
            return False
        row = SignupChallenge.objects.select_for_update().filter(pk=key).first()
        if row and (now < row.sent_at+timedelta(minutes=1) or
                    (row.expires_at > now and not constant_time_compare(row.binding, bound))):
            return False
        start = now if not row or now >= row.window_started+timedelta(hours=1) else row.window_started
        sends = row.sends if row and start == row.window_started else 0
        if sends >= 3 or not global_allowed('signup_send', 20, hours=24) or not global_allowed('email_delivery', 60, hours=24):
            return False
        code = f'{secrets.randbelow(100_000_000):08d}'
        nonce = secrets.token_hex(32)
        SignupChallenge.objects.update_or_create(pk=key, defaults={
            'nonce':nonce, 'digest':mac('signup-code', nonce+code), 'binding':bound,
            'sent_at':now, 'expires_at':now+timedelta(minutes=10),
            'window_started':start, 'sends':sends+1, 'attempts':0, 'used':False})
    if mail993.deliver(email, code, 'signup'):
        return True
    SignupChallenge.objects.filter(pk=key, nonce=nonce).update(used=True,digest='')
    return False


def create_account(form, bound):
    email = form.cleaned_data['email']
    key = mac('signup-email', email)
    with transaction.atomic():
        row = SignupChallenge.objects.select_for_update().filter(pk=key).first()
        if not row or row.used or row.attempts >= 5 or row.expires_at <= timezone.now() or not constant_time_compare(row.binding,bound):
            return None
        if not constant_time_compare(row.digest,mac('signup-code',row.nonce+form.cleaned_data['code'])):
            row.attempts += 1
            if row.attempts >= 5:
                row.used, row.digest = True, ''
            row.save(update_fields=['attempts','used','digest'])
            return None
        row.used, row.digest = True, ''
        row.save(update_fields=['used','digest'])
        try:
            with transaction.atomic():
                user = form.save()
                Profile.objects.create(user=user)
                VerifiedRecoveryEmail.objects.create(user=user,email=email)
        except IntegrityError:
            return None
        return user


@never_cache
@csrf_protect
@require_http_methods(['GET','POST'])
def signup(request):
    if request.user.is_authenticated:
        return redirect('accounts:dashboard')
    if not available():
        return render(request,'accounts/registration_closed99.html',status=403)
    email_form, form, notice = EmailForm(auto_id='send_%s'), SignupForm(), ''
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'send':
            email_form = EmailForm(request.POST, auto_id='send_%s')
            if email_form.is_valid():
                email = email_form.cleaned_data['email']
                issue(email,binding(request,'signup'))
                form = SignupForm(initial={'email':email})
                notice = 'If this address is eligible and the beta email allowance is available, a code may arrive shortly. Check spam or try again later.'
        elif action == 'create':
            if not global_allowed('signup_verify',120):
                return render(request,'accounts/signup995.html',{'email_form':email_form,'form':form,'notice':'Too many requests. Try again later.'},status=429)
            form = SignupForm(request.POST)
            if form.is_valid():
                user = create_account(form,binding(request,'signup'))
                if user:
                    request.session.pop('cs993_flow_signup',None)
                    login(request,user)
                    return redirect('accounts:dashboard')
                notice = 'Account could not be created. Check the code or request a new one in this browser.'
    return render(request,'accounts/signup995.html',{'email_form':email_form,'form':form,'notice':notice})
