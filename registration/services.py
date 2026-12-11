"""Servicios de autenticación, sesiones y políticas de acceso (CP-02)."""

from dataclasses import dataclass

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import (
    ValidationError as DjangoValidationError,
)

from registration.models import UserRole
from registration.repositories import (
    ActivityLogRepository,
    LoginAttemptRepository,
    UserRepository,
)
from shared.exceptions import (
    AccountLockedError,
    AuthenticationError,
    PasswordChangeRequiredError,
    ValidationError,
)

ROLE_CAPABILITIES: dict[str, tuple[str, ...]] = {
    UserRole.EDITOR: (
        "create_article",
        "edit_article",
        "delete_article",
        "manage_multimedia",
        "import_package",
    ),
    UserRole.ADMIN: (
        "create_article",
        "edit_article",
        "delete_article",
        "manage_multimedia",
        "import_package",
        "register_editor",
        "delete_editor",
    ),
}


@dataclass(frozen=True)
class AuthResult:
    """Resultado de una autenticación exitosa."""

    user: object
    role: str
    capabilities: tuple[str, ...]


class AuthenticationService:
    """Lógica de negocio para autenticación y control de intentos."""

    def __init__(
        self,
        user_repo: UserRepository | None = None,
        attempt_repo: LoginAttemptRepository | None = None,
        activity_repo: ActivityLogRepository | None = None,
        *,
        max_attempts: int = 5,
        lockout_minutes: int = 15,
    ):
        self._user_repo = user_repo or UserRepository()
        self._attempt_repo = attempt_repo or LoginAttemptRepository()
        self._activity_repo = activity_repo or ActivityLogRepository()
        self._max_attempts = max_attempts
        self._lockout_minutes = lockout_minutes

    def get_effective_role(self, user) -> str:
        if getattr(user, "is_superuser", False):
            return UserRole.ADMIN
        profile = self._user_repo.get_or_create_profile(user)
        return profile.role

    def get_role_capabilities(self, user) -> tuple[str, ...]:
        role = self.get_effective_role(user)
        return ROLE_CAPABILITIES.get(role, ())

    def _record_failure(self, user, ip_address: str | None) -> None:
        ip_lockout = None
        if ip_address:
            ip_lockout = self._attempt_repo.record_ip_failure(
                ip_address,
                max_attempts=self._max_attempts,
                lockout_minutes=self._lockout_minutes,
            )

        profile = None
        if user is not None:
            profile = self._user_repo.record_failed_attempt(
                user,
                max_attempts=self._max_attempts,
                lockout_minutes=self._lockout_minutes,
            )
            self._activity_repo.record(
                user, "login_failed", "User", user.username
            )

        if (ip_lockout is not None and ip_lockout.is_locked()) or (
            profile is not None and profile.is_locked()
        ):
            raise AccountLockedError(
                "Cuenta o dirección IP bloqueada temporalmente."
            )
        raise AuthenticationError("Credenciales incorrectas")

    def authenticate(
        self,
        identifier: str,
        password: str,
        *,
        ip_address: str | None = None,
    ) -> AuthResult:
        if ip_address and self._attempt_repo.is_ip_locked(ip_address):
            raise AccountLockedError(
                "Demasiados intentos fallidos desde esta dirección IP."
            )

        user = self._user_repo.get_by_identifier(identifier)
        if user is None or not user.is_active:
            self._record_failure(None, ip_address)

        profile = self._user_repo.get_or_create_profile(user)
        if profile.is_locked():
            raise AccountLockedError(
                "La cuenta se encuentra bloqueada temporalmente."
            )

        if not user.check_password(password):
            self._record_failure(user, ip_address)

        self._user_repo.reset_failed_attempts(user)
        if ip_address:
            self._attempt_repo.reset_ip_failures(ip_address)
        self._activity_repo.record(
            user, "login_success", "User", user.username
        )

        if profile.must_change_password:
            raise PasswordChangeRequiredError(
                "Debe definir una contraseña propia.", user=user
            )

        role = self.get_effective_role(user)
        capabilities = ROLE_CAPABILITIES.get(role, ())
        return AuthResult(user=user, role=role, capabilities=capabilities)

    def evaluate_account_status(self, identifier: str) -> str:
        user = self._user_repo.get_by_identifier(identifier)
        if user is None:
            return "activa"
        profile = self._user_repo.get_or_create_profile(user)
        if profile.is_locked():
            return "bloqueada temporalmente"
        return "activa"

    def change_default_password(self, user, new_password: str) -> None:
        try:
            validate_password(new_password, user=user)
        except DjangoValidationError as exc:
            raise ValidationError(
                " ".join(exc.messages),
                field_errors={"new_password": list(exc.messages)},
            ) from exc

        self._user_repo.set_new_password(user, new_password)
        self._activity_repo.record(
            user, "password_changed", "User", user.username
        )
