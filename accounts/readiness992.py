"""Account controls for the invitation-only beta."""
from django import forms
from django.contrib.auth import get_user_model, logout
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import Http404
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_GET, require_http_methods


class DeleteAccountForm(forms.Form):
    password = forms.CharField(strip=False, max_length=4096, widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}))
    confirmation = forms.CharField(max_length=20, label="Type DELETE to confirm")

    def clean_confirmation(self):
        if self.cleaned_data["confirmation"] != "DELETE":
            raise forms.ValidationError("Type DELETE exactly to confirm.")
        return "DELETE"


@never_cache
@require_GET
def privacy(request):
    return render(request, "accounts/privacy992.html")


@never_cache
@require_GET
def terms(request):
    return render(request, "accounts/terms992.html")


@never_cache
@require_GET
def recovery(request):
    return render(request, "accounts/recovery992.html")


@never_cache
@login_required(login_url="accounts:login")
@csrf_protect
@require_http_methods(["GET", "POST"])
def delete_account(request):
    if request.user.is_staff or request.user.is_superuser:
        raise Http404
    form = DeleteAccountForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            user = get_user_model().objects.select_for_update().filter(pk=request.user.pk, is_active=True, is_staff=False, is_superuser=False).first()
            if user is None:
                raise Http404
            if not user.check_password(form.cleaned_data["password"]):
                form.add_error("password", "Current password is incorrect.")
            else:
                user.delete()
                logout(request)
                return redirect("accounts:login")
    return render(request, "accounts/delete992.html", {"form": form})
