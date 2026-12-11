import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.http import HttpResponse
from django.test import RequestFactory

from registration.models import UserRole
from registration.permissions import (
    assert_has_role,
    get_user_role,
    require_role,
)
from registration.repositories import UserRepository
from shared.exceptions import AuthorizationError


@pytest.mark.unit
@pytest.mark.django_db
def test_get_user_role_resolves_anonymous_editor_admin_and_superuser():
    repo = UserRepository()
    editor = repo.create_user_with_role(
        username="ed",
        email="ed@example.com",
        password="Secret#123",
        role=UserRole.EDITOR,
    )
    admin = repo.create_user_with_role(
        username="adm",
        email="adm@example.com",
        password="Secret#123",
        role=UserRole.ADMIN,
    )
    superuser = get_user_model().objects.create_superuser(
        username="su", email="su@example.com", password="Secret#123"
    )

    assert get_user_role(AnonymousUser()) is None
    assert get_user_role(editor) == UserRole.EDITOR
    assert get_user_role(admin) == UserRole.ADMIN
    assert get_user_role(superuser) == UserRole.ADMIN


@pytest.mark.unit
@pytest.mark.django_db
def test_assert_has_role_respects_admin_specialization_and_rejects_others():
    repo = UserRepository()
    editor = repo.create_user_with_role(
        username="ed2",
        email="ed2@example.com",
        password="Secret#123",
        role=UserRole.EDITOR,
    )
    admin = repo.create_user_with_role(
        username="adm2",
        email="adm2@example.com",
        password="Secret#123",
        role=UserRole.ADMIN,
    )

    assert_has_role(editor, (UserRole.EDITOR,))
    assert_has_role(admin, (UserRole.EDITOR,))
    assert_has_role(admin, (UserRole.ADMIN,))

    with pytest.raises(AuthorizationError):
        assert_has_role(editor, (UserRole.ADMIN,))

    with pytest.raises(AuthorizationError):
        assert_has_role(AnonymousUser(), (UserRole.EDITOR,))


@pytest.mark.unit
@pytest.mark.django_db
def test_require_role_decorator_handles_json_and_html_requests():
    repo = UserRepository()
    editor = repo.create_user_with_role(
        username="ed3",
        email="ed3@example.com",
        password="Secret#123",
        role=UserRole.EDITOR,
    )
    admin = repo.create_user_with_role(
        username="adm3",
        email="adm3@example.com",
        password="Secret#123",
        role=UserRole.ADMIN,
    )
    factory = RequestFactory()

    @require_role(UserRole.ADMIN)
    def protected_view(request):
        return HttpResponse("ok")

    anon_api = factory.get("/api/manage/editors/")
    anon_api.user = AnonymousUser()
    assert protected_view(anon_api).status_code == 401

    editor_api = factory.get("/api/manage/editors/")
    editor_api.user = editor
    assert protected_view(editor_api).status_code == 403

    admin_api = factory.get("/api/manage/editors/")
    admin_api.user = admin
    assert protected_view(admin_api).status_code == 200

    anon_html = factory.get("/manage/editors/")
    anon_html.user = AnonymousUser()
    html_response = protected_view(anon_html)
    assert html_response.status_code == 302
    assert "/sign_in/" in html_response["Location"]

    editor_html = factory.get("/manage/editors/")
    editor_html.user = editor
    assert protected_view(editor_html).status_code == 403
