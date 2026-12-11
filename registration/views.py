"""Vistas web y endpoints JSON para inicio de sesión y gestión de sesión."""

import json

from django.conf import settings
from django.contrib.auth import get_user_model, login
from django.http import JsonResponse
from django.shortcuts import redirect
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_GET, require_POST
from django.views.generic import FormView

from registration.forms import ChangeDefaultPasswordForm, SignInForm
from registration.services import AuthenticationService
from shared.exceptions import (
    AccountLockedError,
    AuthenticationError,
    PasswordChangeRequiredError,
    ValidationError,
)


def _client_ip(request) -> str | None:
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def _safe_next_url(request) -> str:
    candidate = request.GET.get("next", "")
    if candidate and url_has_allowed_host_and_scheme(
        candidate,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return candidate
    return settings.LOGIN_REDIRECT_URL


class SignInView(FormView):
    """Vista HTML de inicio de sesión con expiración por inactividad."""

    template_name = "registration/login.html"
    form_class = SignInForm

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect(settings.LOGIN_REDIRECT_URL)
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        service = AuthenticationService()
        try:
            result = service.authenticate(
                form.cleaned_data["username"],
                form.cleaned_data["password"],
                ip_address=_client_ip(self.request),
            )
        except PasswordChangeRequiredError as exc:
            self.request.session["pending_password_change_user_id"] = (
                exc.user.pk
            )
            return redirect("change_password")
        except (AuthenticationError, AccountLockedError) as exc:
            form.add_error(None, str(exc))
            return self.form_invalid(form)

        login(
            self.request,
            result.user,
            backend="django.contrib.auth.backends.ModelBackend",
        )
        self.request.session.set_expiry(settings.SESSION_COOKIE_AGE)
        return redirect(_safe_next_url(self.request))


class ChangeDefaultPasswordView(FormView):
    """Vista HTML para cambio obligatorio de contraseña inicial (RF-12)."""

    template_name = "registration/change_password.html"
    form_class = ChangeDefaultPasswordForm

    def _get_pending_user(self):
        user_id = self.request.session.get("pending_password_change_user_id")
        if not user_id:
            return None
        return get_user_model().objects.filter(pk=user_id).first()

    def dispatch(self, request, *args, **kwargs):
        if self._get_pending_user() is None:
            return redirect("sign_in")
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        user = self._get_pending_user()
        service = AuthenticationService()
        try:
            service.change_default_password(
                user, form.cleaned_data["new_password"]
            )
        except ValidationError as exc:
            form.add_error("new_password", str(exc))
            return self.form_invalid(form)

        self.request.session.pop("pending_password_change_user_id", None)
        return redirect("sign_in")


@require_POST
def api_login(request):
    """Endpoint JSON de autenticación (CU-05)."""
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({"detail": "JSON inválido."}, status=400)

    if not isinstance(payload, dict):
        return JsonResponse({"detail": "Cuerpo JSON inválido."}, status=400)

    identifier = str(
        payload.get("identifier") or payload.get("username") or ""
    ).strip()
    password = str(payload.get("password") or "")
    if not identifier or not password:
        return JsonResponse(
            {"detail": "Debe ingresar usuario y contraseña."}, status=400
        )

    service = AuthenticationService()
    try:
        result = service.authenticate(
            identifier,
            password,
            ip_address=_client_ip(request),
        )
    except PasswordChangeRequiredError as exc:
        request.session["pending_password_change_user_id"] = exc.user.pk
        return JsonResponse(
            {"detail": str(exc), "password_change_required": True},
            status=403,
        )
    except AccountLockedError as exc:
        return JsonResponse({"detail": str(exc)}, status=429)
    except AuthenticationError as exc:
        return JsonResponse({"detail": str(exc)}, status=401)

    login(
        request,
        result.user,
        backend="django.contrib.auth.backends.ModelBackend",
    )
    request.session.set_expiry(settings.SESSION_COOKIE_AGE)
    return JsonResponse(
        {
            "username": result.user.username,
            "role": result.role,
            "capabilities": list(result.capabilities),
            "session_timeout_seconds": settings.SESSION_COOKIE_AGE,
        },
        status=200,
    )


@require_GET
def api_session(request):
    """Retorna la sesión activa y sus capacidades por rol."""
    if not request.user.is_authenticated:
        return JsonResponse({"detail": "Autenticación requerida."}, status=401)

    service = AuthenticationService()
    return JsonResponse(
        {
            "username": request.user.username,
            "role": service.get_effective_role(request.user),
            "capabilities": list(service.get_role_capabilities(request.user)),
        },
        status=200,
    )
