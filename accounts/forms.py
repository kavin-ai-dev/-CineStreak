from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import Profile


class RegisterForm(UserCreationForm):
    error_messages = {**UserCreationForm.error_messages, 'password_mismatch': 'Passwords do not match. Please try again.'}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        username = self.fields['username']
        username.help_text = 'Choose a unique username without spaces. Example: cinema_lover'
        username.error_messages['invalid'] = 'Use letters, numbers or @ . + - _. No spaces.'
        username.error_messages['unique'] = 'That username is taken. Try another one.'
        username.widget.attrs.update({'placeholder': 'cinema_lover', 'autocomplete': 'username', 'autocapitalize': 'none', 'spellcheck': 'false'})
        self.fields['password1'].help_text = 'Use at least 8 characters. Avoid common passwords, numbers-only passwords and personal details.'
        self.fields['password2'].help_text = 'Enter the same password again.'
        self.fields['password2'].error_messages['password_mismatch'] = 'Passwords do not match. Please try again.'
        for key in ('password1', 'password2'):
            self.fields[key].widget.attrs['autocomplete'] = 'new-password'


class ProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ('display_name', 'bio', 'favorite_genres', 'favorite_titles')
        labels = {'favorite_genres': 'Favourite genres', 'favorite_titles': 'Favourite films and series'}
        widgets = {
            'display_name': forms.TextInput(attrs={'placeholder': 'Your cinema name'}),
            'bio': forms.Textarea(attrs={'rows': 3, 'placeholder': 'A little about your love of stories'}),
            'favorite_genres': forms.TextInput(attrs={'placeholder': 'Sci-fi, thriller, Malayalam cinema...'}),
            'favorite_titles': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Your all-time favourites'}),
        }
