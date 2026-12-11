"""Rutas de autenticación y gestión de sesión."""

from django.contrib.auth.views import LogoutView
from django.urls import path

from .views import (
    ChangeDefaultPasswordView,
    SignInView,
    api_login,
    api_session,
)

urlpatterns = [
    path("sign_in/", SignInView.as_view(), name="sign_in"),
    path("sign_out/", LogoutView.as_view(), name="sign_out"),
    path(
        "change_password/",
        ChangeDefaultPasswordView.as_view(),
        name="change_password",
    ),
    path("api/auth/login/", api_login, name="api_login"),
    path("api/auth/session/", api_session, name="api_session"),
]
