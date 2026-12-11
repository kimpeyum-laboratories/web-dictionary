import pytest
from django.contrib.auth import get_user_model

from registration.models import ActivityLog, UserRole
from registration.repositories import UserRepository
from registration.services import AuthenticationService, AuthResult
from shared.exceptions import (
    AccountLockedError,
    AuthenticationError,
    PasswordChangeRequiredError,
    ValidationError,
)


@pytest.mark.unit
@pytest.mark.django_db
def test_authenticate_succeeds_with_email_and_username_for_editor():
    repo = UserRepository()
    editor = repo.create_user_with_role(
        username="kimelfe",
        email="kimelfe@gmail.com",
        password="qJk2l#fH",
        role=UserRole.EDITOR,
    )
    service = AuthenticationService()

    by_email = service.authenticate("kimelfe@gmail.com", "qJk2l#fH")
    by_username = service.authenticate("kimelfe", "qJk2l#fH")

    assert isinstance(by_email, AuthResult)
    assert by_email.user == editor
    assert by_email.role == UserRole.EDITOR
    assert "create_article" in by_email.capabilities
    assert "register_editor" not in by_email.capabilities
    assert by_username.user == editor
    assert (
        ActivityLog.objects.filter(
            actor=editor, action="login_success"
        ).count()
        == 2
    )


@pytest.mark.unit
@pytest.mark.django_db
def test_authenticate_admin_and_superuser_include_admin_capabilities():
    repo = UserRepository()
    admin = repo.create_user_with_role(
        username="admin1",
        email="admin1@example.com",
        password="Admin#123",
        role=UserRole.ADMIN,
    )
    superuser = get_user_model().objects.create_superuser(
        username="root",
        email="root@example.com",
        password="Root#1234",
    )
    service = AuthenticationService()

    admin_res = service.authenticate(admin.email, "Admin#123")
    super_res = service.authenticate(superuser.username, "Root#1234")

    for result in (admin_res, super_res):
        assert result.role == UserRole.ADMIN
        assert "create_article" in result.capabilities
        assert "register_editor" in result.capabilities
        assert "delete_editor" in result.capabilities


@pytest.mark.unit
@pytest.mark.django_db
def test_authenticate_rejects_invalid_credentials_and_unknown_user():
    repo = UserRepository()
    editor = repo.create_user_with_role(
        username="kimelfe",
        email="kimelfe@gmail.com",
        password="qJk2l#fH",
        role=UserRole.EDITOR,
    )
    service = AuthenticationService()

    with pytest.raises(AuthenticationError) as exc_bad_pw:
        service.authenticate("kimelfe@gmail.com", "incorrecta")
    assert str(exc_bad_pw.value) == "Credenciales incorrectas"

    editor.profile.refresh_from_db()
    assert editor.profile.failed_login_attempts == 1
    assert (
        ActivityLog.objects.filter(actor=editor, action="login_failed").count()
        == 1
    )

    with pytest.raises(AuthenticationError) as exc_unknown:
        service.authenticate("desconocido@gmail.com", "cualquiera")
    assert str(exc_unknown.value) == "Credenciales incorrectas"


@pytest.mark.unit
@pytest.mark.django_db
def test_account_locks_after_five_failures_and_resets_on_success():
    repo = UserRepository()
    repo.create_user_with_role(
        username="bloqueo",
        email="bloqueo@example.com",
        password="Clave#123",
        role=UserRole.EDITOR,
    )
    service = AuthenticationService()

    for _ in range(4):
        with pytest.raises(AuthenticationError):
            service.authenticate("bloqueo@example.com", "incorrecta")

    assert service.evaluate_account_status("bloqueo@example.com") == "activa"

    # Un inicio exitoso limpia el historial previo de fallos.
    service.authenticate("bloqueo@example.com", "Clave#123")
    assert service.evaluate_account_status("bloqueo@example.com") == "activa"

    for _ in range(4):
        with pytest.raises(AuthenticationError):
            service.authenticate("bloqueo@example.com", "incorrecta")
    assert service.evaluate_account_status("bloqueo@example.com") == "activa"

    with pytest.raises(AccountLockedError):
        service.authenticate("bloqueo@example.com", "incorrecta")

    assert (
        service.evaluate_account_status("bloqueo@example.com")
        == "bloqueada temporalmente"
    )
    with pytest.raises(AccountLockedError):
        service.authenticate("bloqueo@example.com", "Clave#123")


@pytest.mark.unit
@pytest.mark.django_db
def test_ip_lockout_blocks_even_valid_credentials():
    repo = UserRepository()
    repo.create_user_with_role(
        username="u1",
        email="u1@example.com",
        password="Clave#111",
    )
    repo.create_user_with_role(
        username="u2",
        email="u2@example.com",
        password="Clave#222",
    )
    service = AuthenticationService()

    for _ in range(4):
        with pytest.raises(AuthenticationError):
            service.authenticate(
                "u1@example.com", "incorrecta", ip_address="10.0.0.5"
            )

    with pytest.raises(AccountLockedError):
        service.authenticate(
            "u1@example.com", "incorrecta", ip_address="10.0.0.5"
        )

    with pytest.raises(AccountLockedError):
        service.authenticate(
            "u2@example.com", "Clave#222", ip_address="10.0.0.5"
        )


@pytest.mark.unit
@pytest.mark.django_db
def test_default_password_requires_change_and_rejects_weak_password():
    repo = UserRepository()
    user = repo.create_user_with_role(
        username="nuevo",
        email="nuevo@example.com",
        password="Default#1",
        must_change_password=True,
    )
    service = AuthenticationService()

    with pytest.raises(PasswordChangeRequiredError) as exc_info:
        service.authenticate("nuevo@example.com", "Default#1")
    assert exc_info.value.user == user

    with pytest.raises(ValidationError):
        service.change_default_password(user, "123")

    service.change_default_password(user, "NuevaClave#2026")
    assert ActivityLog.objects.filter(
        actor=user, action="password_changed"
    ).exists()

    result = service.authenticate("nuevo@example.com", "NuevaClave#2026")
    assert result.user == user

    with pytest.raises(AuthenticationError):
        service.authenticate("nuevo@example.com", "Default#1")
