from django import forms
from django.contrib.auth.forms import AuthenticationForm


class SignInForm(AuthenticationForm):
    username = forms.CharField(
        label="Username",
        widget=forms.TextInput(
            attrs={
                "class": "form__field sign-in__field",
                "placeholder": "Enter your username",
                "autocomplete": "username",
            }
        ),
    )
    password = forms.CharField(
        label="Password",
        widget=forms.PasswordInput(
            attrs={
                "class": "form__field sign-in__field",
                "placeholder": "Enter your password",
                "autocomplete": "password",
            }
        ),
    )
    remember_me = forms.BooleanField(
        required=False,
        initial=False,
        label="Keep me logged in",
    )
    error_messages = {
        "invalid_login": ("Please enter a correct username and password."),
        "inactive": "This account is disabled.",
    }
