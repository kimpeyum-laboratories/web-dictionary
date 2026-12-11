from datetime import timedelta

import pytest
from django.utils import timezone

from registration.models import ActivityLog, UserRole
from registration.repositories import (
    ActivityLogRepository,
    LoginAttemptRepository,
    UserRepository,
)


@pytest.mark.unit
@pytest.mark.django_db
def test_create_user_with_role_hashes_password_and_finds_by_identifier():
    repo = UserRepository()

    editor = repo.create_user_with_role(
        username="kimelfe@gmail.com",
        email="kimelfe@gmail.com",
        password="qJk2l#fH",
        role=UserRole.EDITOR,
        must_change_password=True,
    )

    assert editor.password != "qJk2l#fH"
    assert editor.check_password("qJk2l#fH") is True
    assert editor.profile.role == UserRole.EDITOR
    assert editor.profile.must_change_password is True
    assert repo.get_by_identifier("kimelfe@gmail.com") == editor
    assert repo.get_by_identifier("KIMELFE@GMAIL.COM") == editor
    assert repo.get_by_identifier("desconocido@gmail.com") is None


@pytest.mark.unit
@pytest.mark.django_db
def test_record_failed_attempt_locks_on_fifth_failure_and_resets():
    repo = UserRepository()
    user = repo.create_user_with_role(
        username="editor1",
        email="editor1@example.com",
        password="Secret#123",
        role=UserRole.EDITOR,
    )

    for _ in range(4):
        profile = repo.record_failed_attempt(user)
        assert profile.is_locked() is False

    assert profile.failed_login_attempts == 4

    locked_profile = repo.record_failed_attempt(user)
    assert locked_profile.failed_login_attempts == 5
    assert locked_profile.locked_until is not None
    assert locked_profile.locked_until > timezone.now()
    assert locked_profile.is_locked() is True

    reset_profile = repo.reset_failed_attempts(user)
    assert reset_profile.failed_login_attempts == 0
    assert reset_profile.locked_until is None
    assert reset_profile.is_locked() is False


@pytest.mark.unit
@pytest.mark.django_db
def test_set_new_password_updates_hash_and_clears_change_flag():
    repo = UserRepository()
    user = repo.create_user_with_role(
        username="nuevo",
        email="nuevo@example.com",
        password="Temp#123",
        must_change_password=True,
    )

    updated = repo.set_new_password(user, "Propia#987")

    assert updated.check_password("Propia#987") is True
    assert updated.check_password("Temp#123") is False
    assert updated.profile.must_change_password is False


@pytest.mark.unit
@pytest.mark.django_db
def test_ip_lockout_blocks_after_five_failures_and_expires():
    repo = LoginAttemptRepository()
    ip = "192.168.1.50"

    for _ in range(4):
        repo.record_ip_failure(ip)
        assert repo.is_ip_locked(ip) is False

    lockout = repo.record_ip_failure(ip)
    assert repo.is_ip_locked(ip) is True
    assert lockout.failed_attempts == 5

    lockout.locked_until = timezone.now() - timedelta(minutes=1)
    lockout.save()
    assert repo.is_ip_locked(ip) is False

    repo.record_ip_failure(ip)
    repo.reset_ip_failures(ip)
    assert repo.is_ip_locked(ip) is False


@pytest.mark.unit
@pytest.mark.django_db
def test_activity_log_records_actor_action_and_target():
    user_repo = UserRepository()
    log_repo = ActivityLogRepository()
    admin = user_repo.create_user_with_role(
        username="admin_user",
        email="admin@example.com",
        password="Admin#123",
        role=UserRole.ADMIN,
    )

    entry = log_repo.record(
        actor=admin,
        action="CREATE",
        target_type="Article",
        target_id="mapu",
    )

    assert entry.actor == admin
    assert entry.action == "CREATE"
    assert entry.target_type == "Article"
    assert entry.target_id == "mapu"
    assert entry.created_at is not None
    assert ActivityLog.objects.count() == 1
