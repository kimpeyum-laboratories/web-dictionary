"""Repositorios de usuarios, bloqueos por intentos y auditoría."""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from registration.models import (
    ActivityLog,
    IpLockout,
    UserProfile,
    UserRole,
)


def _apply_failure_attempt(
    record,
    counter_field: str,
    max_attempts: int,
    lockout_minutes: int,
) -> None:
    now = timezone.now()
    if record.locked_until is not None and not record.is_locked(now=now):
        setattr(record, counter_field, 1)
        record.locked_until = None
    else:
        current = getattr(record, counter_field) + 1
        setattr(record, counter_field, current)
        if current >= max_attempts:
            record.locked_until = now + timedelta(minutes=lockout_minutes)


class UserRepository:
    """Acceso a datos para cuentas de usuario y sus perfiles."""

    @transaction.atomic
    def create_user_with_role(
        self,
        username: str,
        password: str,
        *,
        email: str = "",
        role: str = UserRole.EDITOR,
        must_change_password: bool = False,
    ):
        user_model = get_user_model()
        user = user_model.objects.create_user(
            username=username,
            email=email,
            password=password,
        )
        profile = UserProfile.objects.create(
            user=user,
            role=role,
            must_change_password=must_change_password,
        )
        user.profile = profile
        return user

    def get_by_identifier(self, identifier: str):
        clean = (identifier or "").strip()
        if not clean:
            return None
        user_model = get_user_model()
        return (
            user_model.objects.select_related("profile")
            .filter(Q(username__iexact=clean) | Q(email__iexact=clean))
            .order_by("id")
            .first()
        )

    def get_or_create_profile(self, user) -> UserProfile:
        profile, _ = UserProfile.objects.get_or_create(user=user)
        user.profile = profile
        return profile

    @transaction.atomic
    def record_failed_attempt(
        self,
        user,
        max_attempts: int = 5,
        lockout_minutes: int = 15,
    ) -> UserProfile:
        profile = self.get_or_create_profile(user)
        _apply_failure_attempt(
            profile,
            "failed_login_attempts",
            max_attempts=max_attempts,
            lockout_minutes=lockout_minutes,
        )
        profile.save(update_fields=["failed_login_attempts", "locked_until"])
        return profile

    @transaction.atomic
    def reset_failed_attempts(self, user) -> UserProfile:
        profile = self.get_or_create_profile(user)
        profile.failed_login_attempts = 0
        profile.locked_until = None
        profile.save(update_fields=["failed_login_attempts", "locked_until"])
        return profile

    @transaction.atomic
    def set_new_password(self, user, new_password: str):
        user.set_password(new_password)
        user.save(update_fields=["password"])
        profile = self.get_or_create_profile(user)
        profile.must_change_password = False
        profile.save(update_fields=["must_change_password"])
        return user


class LoginAttemptRepository:
    """Control de bloqueos temporales por dirección IP."""

    def is_ip_locked(self, ip_address: str) -> bool:
        lockout = IpLockout.objects.filter(ip_address=ip_address).first()
        if lockout is None:
            return False
        return lockout.is_locked()

    @transaction.atomic
    def record_ip_failure(
        self,
        ip_address: str,
        max_attempts: int = 5,
        lockout_minutes: int = 15,
    ) -> IpLockout:
        lockout, _ = IpLockout.objects.get_or_create(ip_address=ip_address)
        _apply_failure_attempt(
            lockout,
            "failed_attempts",
            max_attempts=max_attempts,
            lockout_minutes=lockout_minutes,
        )
        lockout.save(update_fields=["failed_attempts", "locked_until"])
        return lockout

    @transaction.atomic
    def reset_ip_failures(self, ip_address: str) -> None:
        IpLockout.objects.filter(ip_address=ip_address).update(
            failed_attempts=0,
            locked_until=None,
        )


class ActivityLogRepository:
    """Persistencia del registro de actividad (RNF-10)."""

    def record(
        self,
        actor,
        action: str,
        target_type: str,
        target_id: str = "",
    ) -> ActivityLog:
        return ActivityLog.objects.create(
            actor=actor,
            action=action,
            target_type=target_type,
            target_id=str(target_id),
        )
