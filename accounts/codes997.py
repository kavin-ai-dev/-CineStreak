"""Opt-in email-free signup and high-entropy offline account recovery."""
import json
import re
import secrets
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from django import forms
from django.conf import settings
from django.contrib.auth import login, get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import SetPasswordForm
from django.db import IntegrityError, transaction
from django.http import Http404
from django.shortcuts import redirect, render
from django.utils.crypto import constant_time_compare
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_http_methods

from .forms import RegisterForm
from .models import Profile, OfflineRecoveryCodes, RecoveryChallenge
from .recovery993 import mac, global_allowed, ordinary_users

INVALID = 'Unable to reset the password. Check your username, recovery code and password requirements.'
LIMIT = 'The beta request limit has been reached. Please try again later.'


def available():
    return bool(getattr(settings, 'CINESTREAK_OPEN_REGISTRATION', False)
                and getattr(settings, 'CINESTREAK_CODE_SIGNUP', False)
                and getattr(settings, 'CINESTREAK_SUPPORT_EMAIL', '')
                and getattr(settings, 'CINESTREAK_TURNSTILE_SITEKEY', '')
                and getattr(settings, 'CINESTREAK_TURNSTILE_SECRET', '')
                and getattr(settings, 'CINESTREAK_TURNSTILE_HOSTNAME', ''))


def verify_turnstile(token):
    if not isinstance(token, str) or not 1 <= len(token) <= 2048:
        return False
    try:
        data = urlencode({'secret': settings.CINESTREAK_TURNSTILE_SECRET, 'response': token}).encode()
        req = Request('https://challenges.cloudflare.com/turnstile/v0/siteverify', data=data)
        with urlopen(req, timeout=5) as response:
            result = json.loads(response.read(16384))
        return (isinstance(result, dict) and result.get('success') is True
                and result.get('hostname') == settings.CINESTREAK_TURNSTILE_HOSTNAME
                and result.get('action') == 'signup')
    except (OSError, ValueError, TypeError):
        return False


def digest(user, code):
    return mac('offline997', f'{user.pk}:{code}')


def issue_locked(user):
    codes = [secrets.token_hex(16).upper() for _ in range(5)]
    OfflineRecoveryCodes.objects.update_or_create(user=user, defaults={'digests': [digest(user, c) for c in codes]})
    return ['-'.join(c[i:i+4] for i in range(0, len(c), 4)) for c in codes]


def show_codes(request, codes):
    # Only the immediate response contains plaintext; never put codes in sessions or logs.
    return render(request, 'accounts/codes_show997.html', {'codes': codes})


class SignupForm(RegisterForm):
    agree = forms.BooleanField(label='I agree to the beta rules and privacy notice.')
    save_codes = forms.BooleanField(label='I understand that I must save my recovery codes to regain access if I forget my password.')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in ('password1', 'password2'):
            self.fields[field].max_length = 256


class RotateForm(forms.Form):
    password = forms.CharField(strip=False, max_length=4096, widget=forms.PasswordInput(attrs={'autocomplete': 'current-password'}))


class ResetForm(forms.Form):
    username = forms.CharField(max_length=150, widget=forms.TextInput(attrs={'autocomplete': 'username'}))
    code = forms.CharField(max_length=48, widget=forms.PasswordInput(attrs={'autocomplete': 'off'}))
    new_password1 = forms.CharField(label='New password', strip=False, max_length=256, widget=forms.PasswordInput(attrs={'autocomplete': 'new-password'}))
    new_password2 = forms.CharField(label='Confirm new password', strip=False, max_length=256, widget=forms.PasswordInput(attrs={'autocomplete': 'new-password'}))

    def clean_code(self):
        code = self.cleaned_data['code'].replace('-', '').replace(' ', '').upper()
        if not re.fullmatch(r'[0-9A-F]{32}', code):
            raise forms.ValidationError('Enter a complete recovery code.')
        return code


@never_cache
@csrf_protect
@require_http_methods(['GET', 'POST'])
def signup(request):
    if request.user.is_authenticated:
        return redirect('accounts:dashboard')
    if not available():
        return render(request, 'accounts/registration_closed99.html', status=403)
    form = SignupForm(request.POST if request.method == 'POST' else None)
    notice, status = '', 200
    if request.method == 'POST':
        if not global_allowed('offline_signup_attempt', 120):
            notice, status = LIMIT, 429
        elif not verify_turnstile(request.POST.get('cf-turnstile-response')):
            notice, status = 'Bot verification failed. Please try again.', 400
        elif form.is_valid():
            try:
                with transaction.atomic():
                    if not global_allowed('offline_signup_create', 20, hours=24):
                        return render(request, 'accounts/signup997.html', {'form':form, 'sitekey':settings.CINESTREAK_TURNSTILE_SITEKEY, 'notice':LIMIT}, status=429)
                    user = form.save()
                    Profile.objects.create(user=user)
                    codes = issue_locked(user)
            except IntegrityError:
                notice, status = 'Account could not be created. Try another username.', 400
            else:
                login(request, user)
                return show_codes(request, codes)
    return render(request, 'accounts/signup997.html', {'form':form, 'sitekey':settings.CINESTREAK_TURNSTILE_SITEKEY, 'notice':notice}, status=status)


@never_cache
@login_required(login_url='accounts:login')
@csrf_protect
@require_http_methods(['GET','POST'])
def manage_codes(request):
    if request.user.is_staff or request.user.is_superuser:
        raise Http404
    form = RotateForm(request.POST if request.method == 'POST' else None)
    notice, status = '', 200
    if request.method == 'POST':
        if not global_allowed('offline_rotate_attempt', 120):
            notice, status = LIMIT, 429
        elif form.is_valid():
            with transaction.atomic():
                user = ordinary_users().select_for_update().filter(pk=request.user.pk).first()
                if user and user.has_usable_password() and user.check_password(form.cleaned_data['password']):
                    return show_codes(request, issue_locked(user))
            notice, status = 'Current password is incorrect.', 400
    return render(request, 'accounts/codes_manage997.html', {'form':form, 'notice':notice,
        'has_codes':OfflineRecoveryCodes.objects.filter(user=request.user).exists()}, status=status)


@never_cache
@csrf_protect
@require_http_methods(['GET','POST'])
def reset(request):
    if request.user.is_authenticated:
        return redirect('accounts:codes997')
    form = ResetForm(request.POST if request.method == 'POST' else None)
    notice, status = '', 200
    if request.method == 'POST':
        if not global_allowed('offline_reset_attempt', 120):
            notice, status = LIMIT, 429
        elif form.is_valid():
            with transaction.atomic():
                user = ordinary_users().select_for_update().filter(username=form.cleaned_data['username']).first()
                row = OfflineRecoveryCodes.objects.filter(user=user).first() if user and user.has_usable_password() else None
                if row and any(constant_time_compare(d, digest(user, form.cleaned_data['code'])) for d in row.digests):
                    passwords = SetPasswordForm(user, {k:form.cleaned_data[k] for k in ('new_password1','new_password2')})
                    if passwords.is_valid():
                        passwords.save()
                        # A recovery event revokes the whole old set, other pending resets and prior sessions.
                        row.delete()
                        RecoveryChallenge.objects.filter(user=user).update(used=True, digest='')
                        request.session.flush()
                        return redirect('accounts:reset_done997')
                    for name, errors in passwords.errors.items():
                        for error in errors:
                            form.add_error(name if name in form.fields else None, error)
                notice, status = INVALID, 400
        else:
            notice, status = INVALID, 400
    return render(request, 'accounts/codes_reset997.html', {'form':form, 'notice':notice}, status=status)


@never_cache
@require_http_methods(['GET'])
def reset_done(request):
    return render(request, 'accounts/codes_done997.html')
