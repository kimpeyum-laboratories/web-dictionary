import json

import pytest
from django.http import HttpResponse
from django.test import Client, RequestFactory

from dictionary.repositories import ArticleTypeRepository
from registration.models import ActivityLog, UserRole
from registration.permissions import require_role
from registration.repositories import LoginAttemptRepository, UserRepository
from registration.services import AuthenticationService


@pytest.mark.integration
@pytest.mark.django_db
def test_default_password_change_login_article_creation_and_logout_flow(
    client, settings, tmp_path
):
    settings.PUBLISHED_PAGES_DIR = tmp_path
    ArticleTypeRepository().get_or_create("Entrada")
    editor = UserRepository().create_user_with_role(
        username="kimelfe",
        email="kimelfe@gmail.com",
        password="TempPassword#1",
        role=UserRole.EDITOR,
        must_change_password=True,
    )

    first_login = client.post(
        "/api/auth/login/",
        data=json.dumps(
            {"identifier": "kimelfe@gmail.com", "password": "TempPassword#1"}
        ),
        content_type="application/json",
    )
    assert first_login.status_code == 403
    assert first_login.json()["password_change_required"] is True

    AuthenticationService().change_default_password(
        editor, "PropiaSegura#2026"
    )

    second_login = client.post(
        "/api/auth/login/",
        data=json.dumps(
            {
                "identifier": "kimelfe@gmail.com",
                "password": "PropiaSegura#2026",
            }
        ),
        content_type="application/json",
    )
    assert second_login.status_code == 200
    assert second_login.json()["session_timeout_seconds"] == 1800

    create_resp = client.post(
        "/api/manage/articles/",
        data=json.dumps(
            {
                "url": "mapu",
                "article_type": "Entrada",
                "content": "Tierra",
            }
        ),
        content_type="application/json",
    )
    assert create_resp.status_code == 201

    logout_resp = client.post("/sign_out/")
    assert logout_resp.status_code == 302

    blocked_after_logout = client.post(
        "/api/manage/articles/",
        data=json.dumps(
            {
                "url": "wenu",
                "article_type": "Entrada",
                "content": "Cielo",
            }
        ),
        content_type="application/json",
    )
    assert blocked_after_logout.status_code == 401

    actions = set(
        ActivityLog.objects.filter(actor=editor).values_list(
            "action", flat=True
        )
    )
    assert {"password_changed", "login_success", "create_article"}.issubset(
        actions
    )


@pytest.mark.integration
@pytest.mark.django_db
def test_lockout_blocks_ip_and_account_then_recovers_after_reset(client):
    repo = UserRepository()
    repo.create_user_with_role(
        username="lock1",
        email="lock1@example.com",
        password="Clave1#123",
        role=UserRole.EDITOR,
    )
    repo.create_user_with_role(
        username="lock2",
        email="lock2@example.com",
        password="Clave2#123",
        role=UserRole.EDITOR,
    )
    ip = "10.20.30.40"
    auth_service = AuthenticationService()

    for _ in range(4):
        resp = client.post(
            "/api/auth/login/",
            data=json.dumps(
                {"identifier": "lock1@example.com", "password": "mal"}
            ),
            content_type="application/json",
            REMOTE_ADDR=ip,
        )
        assert resp.status_code == 401

    assert (
        auth_service.evaluate_account_status("lock1@example.com") == "activa"
    )

    fifth = client.post(
        "/api/auth/login/",
        data=json.dumps(
            {"identifier": "lock1@example.com", "password": "mal"}
        ),
        content_type="application/json",
        REMOTE_ADDR=ip,
    )
    assert fifth.status_code == 429
    assert (
        auth_service.evaluate_account_status("lock1@example.com")
        == "bloqueada temporalmente"
    )

    ip_blocked = client.post(
        "/api/auth/login/",
        data=json.dumps(
            {"identifier": "lock2@example.com", "password": "Clave2#123"}
        ),
        content_type="application/json",
        REMOTE_ADDR=ip,
    )
    assert ip_blocked.status_code == 429

    LoginAttemptRepository().reset_ip_failures(ip)

    recovered = client.post(
        "/api/auth/login/",
        data=json.dumps(
            {"identifier": "lock2@example.com", "password": "Clave2#123"}
        ),
        content_type="application/json",
        REMOTE_ADDR=ip,
    )
    assert recovered.status_code == 200
    assert client.get("/api/manage/articles/form/").status_code == 200


@pytest.mark.integration
@pytest.mark.django_db
def test_role_hierarchy_allows_admin_and_blocks_editor_on_admin_boundary(
    settings, tmp_path
):
    settings.PUBLISHED_PAGES_DIR = tmp_path
    ArticleTypeRepository().get_or_create("Entrada")
    repo = UserRepository()
    editor = repo.create_user_with_role(
        username="ed_role",
        email="ed_role@example.com",
        password="Editor#123",
        role=UserRole.EDITOR,
    )
    admin = repo.create_user_with_role(
        username="adm_role",
        email="adm_role@example.com",
        password="Admin#1234",
        role=UserRole.ADMIN,
    )

    @require_role(UserRole.ADMIN)
    def admin_only_endpoint(request):
        return HttpResponse("admin ok")

    factory = RequestFactory()
    req_editor = factory.get("/api/manage/editors/")
    req_editor.user = editor
    assert admin_only_endpoint(req_editor).status_code == 403

    req_admin = factory.get("/api/manage/editors/")
    req_admin.user = admin
    assert admin_only_endpoint(req_admin).status_code == 200

    editor_client = Client()
    admin_client = Client()
    assert (
        editor_client.post(
            "/api/auth/login/",
            data=json.dumps(
                {"identifier": "ed_role@example.com", "password": "Editor#123"}
            ),
            content_type="application/json",
        ).status_code
        == 200
    )
    assert (
        admin_client.post(
            "/api/auth/login/",
            data=json.dumps(
                {
                    "identifier": "adm_role@example.com",
                    "password": "Admin#1234",
                }
            ),
            content_type="application/json",
        ).status_code
        == 200
    )

    for client_instance, url_slug in (
        (editor_client, "mapu-ed"),
        (admin_client, "mapu-adm"),
    ):
        resp = client_instance.post(
            "/api/manage/articles/",
            data=json.dumps(
                {
                    "url": url_slug,
                    "article_type": "Entrada",
                    "content": "Contenido permitido",
                }
            ),
            content_type="application/json",
        )
        assert resp.status_code == 201
