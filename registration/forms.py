from django import forms
from django.contrib.auth.forms import AuthenticationForm


class SignInForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.error_messages["required"] = "Este campo es obligatorio."

    username = forms.CharField(
        label="Usuario",
        widget=forms.TextInput(
            attrs={
                "class": "kpw-input__input login-form__field",
                "placeholder": "Escribe tu nombre de usuario",
                "autocomplete": "username",
            }
        ),
    )
    password = forms.CharField(
        label="Contraseña",
        widget=forms.PasswordInput(
            attrs={
                "class": "kpw-input__input login-form__field",
                "placeholder": "Escribe tu contraseña",
                "autocomplete": "password",
            }
        ),
    )
    remember_me = forms.BooleanField(
        required=False,
        initial=False,
        label="Mantén mi sesión iniciada",
    )
    error_messages = {
        "invalid_login": (
            "Comprueba tu contraseña y nombre de usuario e inténtelo de nuevo."
        ),
        "inactive": "Esta cuenta está deshabilitada.",
    }
