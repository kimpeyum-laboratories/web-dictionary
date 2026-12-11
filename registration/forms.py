"""Formularios de autenticación y cambio obligatorio de contraseña."""

from django import forms


class SignInForm(forms.Form):
    """Formulario de inicio de sesión por usuario o correo."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.error_messages["required"] = "Este campo es obligatorio."

    username = forms.CharField(
        label="Usuario",
        widget=forms.TextInput(
            attrs={
                "class": "kpw-input login-form__field",
                "placeholder": "Escribe tu nombre de usuario o correo",
                "autocomplete": "username",
            }
        ),
    )
    password = forms.CharField(
        label="Contraseña",
        widget=forms.PasswordInput(
            attrs={
                "class": "kpw-input login-form__field",
                "placeholder": "Escribe tu contraseña",
                "autocomplete": "current-password",
            }
        ),
    )
    remember_me = forms.BooleanField(
        required=False,
        initial=False,
        label="Mantén mi sesión iniciada",
    )


class ChangeDefaultPasswordForm(forms.Form):
    """Formulario para definir contraseña propia en el primer acceso."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.error_messages["required"] = "Este campo es obligatorio."

    new_password = forms.CharField(
        label="Nueva contraseña",
        widget=forms.PasswordInput(
            attrs={
                "class": "kpw-input login-form__field",
                "placeholder": "Escribe tu nueva contraseña",
                "autocomplete": "new-password",
            }
        ),
    )
    confirm_password = forms.CharField(
        label="Confirmar contraseña",
        widget=forms.PasswordInput(
            attrs={
                "class": "kpw-input login-form__field",
                "placeholder": "Repite tu nueva contraseña",
                "autocomplete": "new-password",
            }
        ),
    )

    def clean(self):
        cleaned = super().clean()
        pwd = cleaned.get("new_password")
        confirm = cleaned.get("confirm_password")
        if pwd and confirm and pwd != confirm:
            self.add_error("confirm_password", "Las contraseñas no coinciden.")
        return cleaned
