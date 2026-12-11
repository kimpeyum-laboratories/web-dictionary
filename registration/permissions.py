"""Control de acceso por rol para vistas y servicios (CP-01 / RNF-08)."""

from functools import wraps

from django.conf import settings
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import redirect, resolve_url

from registration.models import UserProfile, UserRole
from shared.exceptions import AuthorizationError


def get_user_role(user) -> str | None:
    """Retorna el rol efectivo del usuario o None si no está autenticado."""
    if not user or not getattr(user, "is_authenticated", False):
        return None
    if getattr(user, "is_superuser", False):
        return UserRole.ADMIN
    profile = getattr(user, "profile", None)
    if profile is None:
        profile, _ = UserProfile.objects.get_or_create(user=user)
        user.profile = profile
    return profile.role


def has_required_role(user, allowed_roles: tuple[str, ...]) -> bool:
    """Evalúa si el rol del usuario satisface los roles permitidos."""
    role = get_user_role(user)
    if role is None:
        return False
    if role == UserRole.ADMIN:
        return True
    return role in allowed_roles


def assert_has_role(user, allowed_roles: tuple[str, ...]) -> None:
    """Valida el rol y lanza AuthorizationError si no está autorizado."""
    if not has_required_role(user, allowed_roles):
        raise AuthorizationError(
            "No posee permisos para realizar esta acción."
        )


def wants_json(request) -> bool:
    """Determina si la solicitud espera respuesta JSON."""
    accept = request.headers.get("Accept", "")
    content_type = getattr(request, "content_type", "") or ""
    return (
        request.path.startswith("/api/")
        or "application/json" in accept
        or "application/json" in content_type
    )


def require_role(*allowed_roles: str):
    """Decorador que restringe el acceso por sesión activa y rol."""

    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            user = getattr(request, "user", None)
            if not getattr(user, "is_authenticated", False):
                if wants_json(request):
                    return JsonResponse(
                        {"detail": "Autenticación requerida."},
                        status=401,
                    )
                login_url = resolve_url(settings.LOGIN_URL)
                return redirect(f"{login_url}?next={request.get_full_path()}")

            if not has_required_role(user, allowed_roles):
                if wants_json(request):
                    return JsonResponse(
                        {"detail": "No tiene permisos suficientes."},
                        status=403,
                    )
                return HttpResponseForbidden("No tiene permisos suficientes.")

            return view_func(request, *args, **kwargs)

        return _wrapped

    return decorator
