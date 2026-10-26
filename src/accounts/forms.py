from django import forms
from django.contrib.auth import authenticate, password_validation

from .models import User


class SignInForm(forms.Form):
    email = forms.EmailField(widget=forms.EmailInput(attrs={'autocomplete': 'email'}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={'autocomplete': 'current-password'}))

    def __init__(self, *args, request=None, **kwargs):
        self.request = request
        self.user = None
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned = super().clean()
        email, password = cleaned.get('email'), cleaned.get('password')
        if email and password:
            # The email is the username (see SignUpForm), so it is matched lowercased.
            self.user = authenticate(self.request, username=email.lower(), password=password)
            if self.user is None:
                raise forms.ValidationError("That email and password don't match.")
        return cleaned


class SignUpForm(forms.Form):
    """Clients self-register (PRD §3). The barber account comes from `create_barber`."""

    name = forms.CharField(max_length=150, widget=forms.TextInput(attrs={'autocomplete': 'name'}))
    email = forms.EmailField(widget=forms.EmailInput(attrs={'autocomplete': 'email'}))
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'autocomplete': 'new-password'}),
        help_text='At least 8 characters.',
    )

    def clean_email(self):
        email = self.cleaned_data['email'].lower()
        if User.objects.filter(username=email).exists():
            raise forms.ValidationError('An account with that email already exists. Sign in instead.')
        return email

    def clean(self):
        cleaned = super().clean()
        if cleaned.get('password'):
            candidate = User(username=cleaned.get('email', ''), email=cleaned.get('email', ''), first_name=cleaned.get('name', ''))
            try:
                password_validation.validate_password(cleaned['password'], candidate)
            except forms.ValidationError as error:
                self.add_error('password', error)
        return cleaned

    def save(self):
        return User.objects.create_user(
            username=self.cleaned_data['email'],
            email=self.cleaned_data['email'],
            password=self.cleaned_data['password'],
            first_name=self.cleaned_data['name'],
            role=User.Role.CLIENT,
        )
