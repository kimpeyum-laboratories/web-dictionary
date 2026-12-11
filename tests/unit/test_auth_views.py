import json

import pytest

from registration.models import UserRole
from registration.repositories import UserRepository


@pytest.mark.unit
@pytest.mark.django_db
def test_sign_in_view_renders_and_authenticates_with_session_expiry(client):
    UserRepository().create_user_with_role(
        username="kimelfe",
        email="kimelfe@gmail.com",
        password="qJk2l#fH",
        role=UserRole.EDITOR,
    )

    get_resp = client.get("/sign_in/")
    assert get_resp.status_code == 200

    post_resp = client.post(
        "/sign_in/",
        data={
            "username": "kimelfe@gmail.com",
            "password": "qJk2l#fH",
            "remember_me": "on",
        },
    )

    assert post_resp.status_code == 302
    assert post_resp["Location"] == "/"
    assert "_auth_user_id" in client.session
    assert client.session.get("_session_expiry") == 1800


@pytest.mark.unit
@pytest.mark.django_db
def test_sign_in_view_rejects_invalid_credentials(client):
    UserRepository().create_user_with_role(
        username="kimelfe",
        email="kimelfe@gmail.com",
        password="qJk2l#fH",
    )

    resp = client.post(
        "/sign_in/",
        data={"username": "kimelfe@gmail.com", "password": "incorrecta"},
    )

    assert resp.status_code == 200
    assert "Credenciales incorrectas" in resp.content.decode("utf-8")
    assert "_auth_user_id" not in client.session


@pytest.mark.unit
@pytest.mark.django_db
def test_sign_in_forces_default_password_change_flow(client):
    UserRepository().create_user_with_role(
        username="nuevo_editor",
        email="nuevo_editor@gmail.com",
        password="Default#1",
        must_change_password=True,
    )

    login_resp = client.post(
        "/sign_in/",
        data={
            "username": "nuevo_editor@gmail.com",
            "password": "Default#1",
        },
    )
    assert login_resp.status_code == 302
    assert login_resp["Location"] == "/change_password/"
    assert "_auth_user_id" not in client.session

    weak_resp = client.post(
        "/change_password/",
        data={"new_password": "123", "confirm_password": "123"},
    )
    assert weak_resp.status_code == 200

    valid_resp = client.post(
        "/change_password/",
        data={
            "new_password": "PropiaSegura#2026",
            "confirm_password": "PropiaSegura#2026",
        },
    )
    assert valid_resp.status_code == 302
    assert valid_resp["Location"] == "/sign_in/"

    retry_login = client.post(
        "/sign_in/",
        data={
            "username": "nuevo_editor@gmail.com",
            "password": "PropiaSegura#2026",
        },
    )
    assert retry_login.status_code == 302
    assert "_auth_user_id" in client.session


@pytest.mark.unit
@pytest.mark.django_db
def test_api_login_and_session_lifecycle(client):
    UserRepository().create_user_with_role(
        username="kimelfe",
        email="kimelfe@gmail.com",
        password="qJk2l#fH",
        role=UserRole.EDITOR,
    )
    UserRepository().create_user_with_role(
        username="pendiente",
        email="pendiente@gmail.com",
        password="Default#1",
        must_change_password=True,
    )

    anon_session = client.get("/api/auth/session/")
    assert anon_session.status_code == 401

    bad_resp = client.post(
        "/api/auth/login/",
        data=json.dumps(
            {"identifier": "kimelfe@gmail.com", "password": "wrong"}
        ),
        content_type="application/json",
    )
    assert bad_resp.status_code == 401
    assert bad_resp.json()["detail"] == "Credenciales incorrectas"

    pending_resp = client.post(
        "/api/auth/login/",
        data=json.dumps(
            {"identifier": "pendiente@gmail.com", "password": "Default#1"}
        ),
        content_type="application/json",
    )
    assert pending_resp.status_code == 403
    assert pending_resp.json()["password_change_required"] is True

    ok_resp = client.post(
        "/api/auth/login/",
        data=json.dumps(
            {"identifier": "kimelfe@gmail.com", "password": "qJk2l#fH"}
        ),
        content_type="application/json",
    )
    assert ok_resp.status_code == 200
    payload = ok_resp.json()
    assert payload["role"] == UserRole.EDITOR
    assert "create_article" in payload["capabilities"]

    active_session = client.get("/api/auth/session/")
    assert active_session.status_code == 200
    assert active_session.json()["username"] == "kimelfe"
    assert active_session.json()["role"] == UserRole.EDITOR

    logout_resp = client.post("/sign_out/")
    assert logout_resp.status_code == 302
    assert client.get("/api/auth/session/").status_code == 401


@pytest.mark.unit
@pytest.mark.django_db
def test_api_login_returns_429_when_locked_after_five_failures(client):
    UserRepository().create_user_with_role(
        username="lockuser",
        email="lockuser@gmail.com",
        password="Clave#123",
    )

    for _ in range(4):
        resp = client.post(
            "/api/auth/login/",
            data=json.dumps(
                {"identifier": "lockuser@gmail.com", "password": "mal"}
            ),
            content_type="application/json",
        )
        assert resp.status_code == 401

    locked_resp = client.post(
        "/api/auth/login/",
        data=json.dumps(
            {"identifier": "lockuser@gmail.com", "password": "mal"}
        ),
        content_type="application/json",
    )
    assert locked_resp.status_code == 429
