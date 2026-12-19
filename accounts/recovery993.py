"""Verified recovery addresses and single-use, session-bound email codes."""
import secrets
from datetime import timedelta
from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import SetPasswordForm
from django.db import IntegrityError, transaction
from django.http import Http404
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.crypto import salted_hmac, constant_time_compare
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_http_methods
from . import mail993
from .models import RecoveryChallenge, RecoveryRate, VerifiedRecoveryEmail, OfflineRecoveryCodes

GENERIC = 'If an eligible account has that verified address, a code may arrive shortly. Check your inbox and spam folder, or contact your beta administrator.'
INVALID = 'The code is invalid or expired. Request a new code and use the same browser.'


def mac(label, value):
    return salted_hmac('cinestreak993.'+label, value, algorithm='sha256').hexdigest()


def binding(request, purpose):
    key = 'cs993_flow_'+purpose
    if key not in request.session:
        request.session[key] = secrets.token_hex(32)
    return mac('session', request.session[key])


def ordinary_users():
    return get_user_model().objects.filter(is_active=True, is_staff=False, is_superuser=False)


def global_allowed(key, limit, hours=1):
    now = timezone.now()
    with transaction.atomic():
        row, _ = RecoveryRate.objects.select_for_update().get_or_create(key=key, defaults={'window_started':now})
        if now >= row.window_started + timedelta(hours=hours):
            row.window_started, row.hits = now, 0
        if row.hits >= limit:
            return False
        row.hits += 1
        row.save(update_fields=['window_started','hits'])
        return True


class EmailForm(forms.Form):
    email = forms.EmailField(max_length=254, widget=forms.EmailInput(attrs={'autocomplete':'email'}))

    def clean_email(self):
        value = self.cleaned_data['email'].strip().lower()
        if len(value) > 254:
            raise forms.ValidationError('Email address is too long.')
        return value


class LinkForm(EmailForm):
    password = forms.CharField(strip=False, max_length=4096, widget=forms.PasswordInput(attrs={'autocomplete':'current-password'}))


class CodeForm(forms.Form):
    code = forms.RegexField(regex=r'\A[0-9]{8}\Z', min_length=8, max_length=8, widget=forms.TextInput(attrs={'autocomplete':'one-time-code','inputmode':'numeric'}))


class ResetForm(CodeForm):
    new_password1 = forms.CharField(label='New password', strip=False, max_length=4096, widget=forms.PasswordInput(attrs={'autocomplete':'new-password'}))
    new_password2 = forms.CharField(label='Confirm new password', strip=False, max_length=4096, widget=forms.PasswordInput(attrs={'autocomplete':'new-password'}))


def issue(user_id, purpose, email, bound, password=None):
    """Lock account first on every mutation; retain send budget even after use."""
    now = timezone.now()
    with transaction.atomic():
        user = ordinary_users().select_for_update().filter(pk=user_id).first()
        if user is None or not user.has_usable_password():
            return False
        if purpose == 'link' and not user.check_password(password):
            return False
        if purpose == 'reset' and not VerifiedRecoveryEmail.objects.filter(user=user,email=email).exists():
            return False
        old = RecoveryChallenge.objects.filter(user=user,purpose=purpose).first()
        start = now if old is None or now >= old.window_started + timedelta(hours=1) else old.window_started
        sends = old.sends if old and start == old.window_started else 0
        if old and (now < old.sent_at + timedelta(seconds=60) or sends >= 5):
            return False
        if not global_allowed('email_delivery', 60, hours=24):
            return False
        code = f'{secrets.randbelow(100_000_000):08d}'
        nonce = secrets.token_hex(32)
        row, _ = RecoveryChallenge.objects.update_or_create(user=user,purpose=purpose,defaults={
            'email':email,'nonce':nonce,'digest':mac('otp',nonce+code),'binding':bound,
            'credential':mac('password',user.password),'expires_at':now+timedelta(minutes=10),
            'sent_at':now,'attempts':0,'window_started':start,'sends':sends+1,'used':False})
    if mail993.deliver(email,code,purpose):
        return True
    RecoveryChallenge.objects.filter(pk=row.pk,nonce=nonce).update(used=True,digest='')
    return False


def validate_locked(user, purpose, code, bound):
    row = RecoveryChallenge.objects.filter(user=user,purpose=purpose).first()
    if (not row or row.used or row.attempts >= 5 or row.expires_at <= timezone.now() or
        not constant_time_compare(row.binding,bound) or not constant_time_compare(row.credential,mac('password',user.password))):
        return None
    if not constant_time_compare(row.digest,mac('otp',row.nonce+code)):
        row.attempts += 1
        if row.attempts >= 5:
            row.used, row.digest = True, ''
        row.save(update_fields=['attempts','used','digest'])
        return None
    return row


def consume(row):
    row.used, row.digest = True, ''
    row.save(update_fields=['used','digest'])


@never_cache
@login_required(login_url='accounts:login')
@csrf_protect
@require_http_methods(['GET','POST'])
def link_email(request):
    if request.user.is_staff or request.user.is_superuser:
        raise Http404
    active = mail993.enabled()
    email_form, code_form = LinkForm(), CodeForm()
    notice = ''
    if active and request.method == 'POST':
        action = request.POST.get('action')
        if not global_allowed('link_requests', 240):
            notice = 'Too many requests. Try again later.'
        elif action == 'send':
            email_form = LinkForm(request.POST)
            if email_form.is_valid():
                if issue(request.user.pk,'link',email_form.cleaned_data['email'],binding(request,'link'),email_form.cleaned_data['password']):
                    notice = 'Code sent. Check your inbox.'
                else:
                    notice = 'Unable to send a code. Check your current password, wait at least one minute, or contact the beta administrator.'
        elif action == 'verify':
            code_form = CodeForm(request.POST)
            if code_form.is_valid():
                with transaction.atomic():
                    user = ordinary_users().select_for_update().filter(pk=request.user.pk).first()
                    row = validate_locked(user,'link',code_form.cleaned_data['code'],binding(request,'link')) if user else None
                    if row:
                        try:
                            with transaction.atomic():
                                VerifiedRecoveryEmail.objects.update_or_create(user=user,defaults={'email':row.email})
                        except IntegrityError:
                            notice = 'This address cannot be linked. Use a different address.'
                            consume(row)
                        else:
                            consume(row)
                            RecoveryChallenge.objects.filter(user=user,purpose='reset').update(used=True,digest='')
                            request.session.pop('cs993_flow_link',None)
                            return redirect('accounts:email993')
                    else:
                        notice = INVALID
    verified = VerifiedRecoveryEmail.objects.filter(user=request.user).first()
    return render(request,'accounts/email993.html',{'enabled':active,'email_form':email_form,'code_form':code_form,'verified':verified,'notice':notice})


@never_cache
@csrf_protect
@require_http_methods(['GET','POST'])
def recovery(request):
    active = mail993.enabled()
    email_form, reset_form = EmailForm(), ResetForm()
    notice = ''
    if active and request.method == 'POST':
        action = request.POST.get('action')
        if not global_allowed('reset_requests', 360):
            notice = 'Too many requests. Try again later.'
        elif action == 'send':
            email_form = EmailForm(request.POST)
            if email_form.is_valid():
                email = email_form.cleaned_data['email']
                match = VerifiedRecoveryEmail.objects.filter(email=email,user__is_active=True,user__is_staff=False,user__is_superuser=False).first()
                request.session['cs993_reset_user'] = match.user_id if match else None
                bound = binding(request,'reset')
                if match:
                    issue(match.user_id,'reset',email,bound)
                notice = GENERIC
        elif action == 'reset':
            reset_form = ResetForm(request.POST)
            if reset_form.is_valid():
                with transaction.atomic():
                    user = ordinary_users().select_for_update().filter(pk=request.session.get('cs993_reset_user')).first()
                    row = validate_locked(user,'reset',reset_form.cleaned_data['code'],binding(request,'reset')) if user else None
                    if row and VerifiedRecoveryEmail.objects.filter(user=user,email=row.email).exists():
                        passwords = SetPasswordForm(user, {'new_password1':reset_form.cleaned_data['new_password1'],'new_password2':reset_form.cleaned_data['new_password2']})
                        if passwords.is_valid():
                            passwords.save()
                            OfflineRecoveryCodes.objects.filter(user=user).delete()
                            RecoveryChallenge.objects.filter(user=user).update(used=True,digest='')
                            # Old authenticated sessions fail Django's password hash check.
                            request.session.flush()
                            return redirect('accounts:reset_done993')
                        for name, errors in passwords.errors.items():
                            for error in errors:
                                reset_form.add_error(name if name in reset_form.fields else None,error)
                    else:
                        notice = INVALID
    return render(request,'accounts/recovery992.html',{'enabled':active,'email_form':email_form,'reset_form':reset_form,'notice':notice})


@never_cache
@require_http_methods(['GET'])
def reset_done(request):
    return render(request,'accounts/reset_done993.html')
