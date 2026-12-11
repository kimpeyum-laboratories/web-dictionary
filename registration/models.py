"""Modelos de cuentas, roles, bloqueo y auditoría."""

from django.conf import settings
from django.db import models
from django.utils import timezone

from shared.models import BaseUniqueModel


def _is_lock_active(locked_until, now=None) -> bool:
    current_time = now or timezone.now()
    return locked_until is not None and locked_until > current_time


class UserRole(models.TextChoices):
    """Roles autorizados en el sistema de administración."""

    EDITOR = "editor", "Editor"
    ADMIN = "administrador", "Administrador"


class UserProfile(BaseUniqueModel):
    """Perfil extendido con rol, cambio inicial y control de intentos."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    role = models.CharField(
        max_length=32,
        choices=UserRole.choices,
        default=UserRole.EDITOR,
    )
    must_change_password = models.BooleanField(default=False)
    failed_login_attempts = models.PositiveIntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)

    def is_locked(self, now=None) -> bool:
        return _is_lock_active(self.locked_until, now=now)

    def __str__(self) -> str:
        return f"{self.user.username} ({self.role})"


class IpLockout(BaseUniqueModel):
    """Control temporal de intentos fallidos por dirección IP (RNF-07)."""

    ip_address = models.GenericIPAddressField(unique=True)
    failed_attempts = models.PositiveIntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)

    def is_locked(self, now=None) -> bool:
        return _is_lock_active(self.locked_until, now=now)

    def __str__(self) -> str:
        return self.ip_address


class ActivityLog(BaseUniqueModel):
    """Registro de auditoría de operaciones relevantes (RNF-10)."""

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="activity_logs",
    )
    action = models.CharField(max_length=64)
    target_type = models.CharField(max_length=64)
    target_id = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"{self.action}:{self.target_type}:{self.target_id}"
