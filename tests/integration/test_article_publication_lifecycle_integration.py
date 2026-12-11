import json
import os

import pytest
from django.test import Client

from dictionary.repositories import ArticleRepository, ArticleTypeRepository
from dictionary.services import ArticleConsultationService
from registration.models import ActivityLog, UserRole
from registration.repositories import UserRepository


@pytest.mark.integration
@pytest.mark.django_db
def test_full_create_publish_consult_edit_delete_unpublish_flow(
    client, settings, tmp_path
):
    settings.PUBLISHED_PAGES_DIR = tmp_path
    ArticleTypeRepository().get_or_create("Entrada")
    editor = UserRepository().create_user_with_role(
        username="kimelfe",
        email="kimelfe@gmail.com",
        password="qJk2l#fH",
        role=UserRole.EDITOR,
    )
    assert (
        client.post(
            "/api/auth/login/",
            data=json.dumps(
                {"identifier": "kimelfe@gmail.com", "password": "qJk2l#fH"}
            ),
            content_type="application/json",
        ).status_code
        == 200
    )

    create_resp = client.post(
        "/api/manage/articles/",
        data=json.dumps(
            {
                "url": "rüpü",
                "article_type": "Entrada",
                "content": "ñuke, trarilongko",
            }
        ),
        content_type="application/json",
    )
    assert create_resp.status_code == 201
    article_id = create_resp.json()["identifier"]

    repo = ArticleRepository()
    persisted = repo.get_by_id(article_id)
    assert persisted is not None
    assert persisted.version == 1

    page_file = tmp_path / f"{article_id}.html"
    assert page_file.exists()
    html_v1 = page_file.read_text(encoding="utf-8")
    assert "rüpü" in html_v1
    assert "ñuke, trarilongko" in html_v1

    consulted = ArticleConsultationService().consult_by_url("rüpü")
    assert consulted.mode == "single"
    assert consulted.article.identifier == persisted.identifier
    assert (
        client.get("/api/articles/rüpü/").json()["article"]["content"]
        == "ñuke, trarilongko"
    )

    edit_resp = client.put(
        f"/api/manage/articles/{article_id}/",
        data=json.dumps(
            {"expected_version": 1, "content": "Camino actualizado"}
        ),
        content_type="application/json",
    )
    assert edit_resp.status_code == 200
    assert edit_resp.json()["version"] == 2
    assert repo.get_by_id(article_id).version == 2
    assert "Camino actualizado" in page_file.read_text(encoding="utf-8")
    assert (
        client.get("/api/articles/rüpü/").json()["article"]["content"]
        == "Camino actualizado"
    )

    delete_resp = client.delete(
        f"/api/manage/articles/{article_id}/",
        data=json.dumps({"confirmed": True}),
        content_type="application/json",
    )
    assert delete_resp.status_code == 200
    assert repo.get_by_id(article_id) is None
    assert not page_file.exists()
    assert client.get("/api/articles/rüpü/").status_code == 404

    logged_actions = list(
        ActivityLog.objects.filter(
            actor=editor, target_id=article_id
        ).values_list("action", flat=True)
    )
    assert set(logged_actions) == {
        "create_article",
        "edit_article",
        "delete_article",
    }


@pytest.mark.integration
@pytest.mark.django_db
def test_concurrent_editors_and_shared_url_disambiguation_flow(
    settings, tmp_path
):
    settings.PUBLISHED_PAGES_DIR = tmp_path
    ArticleTypeRepository().get_or_create("Entrada")
    user_repo = UserRepository()
    user_repo.create_user_with_role(
        username="editor_a",
        email="editor_a@example.com",
        password="EditorA#123",
    )
    user_repo.create_user_with_role(
        username="editor_b",
        email="editor_b@example.com",
        password="EditorB#123",
    )

    client_a = Client()
    client_b = Client()
    assert (
        client_a.post(
            "/api/auth/login/",
            data=json.dumps(
                {
                    "identifier": "editor_a@example.com",
                    "password": "EditorA#123",
                }
            ),
            content_type="application/json",
        ).status_code
        == 200
    )
    assert (
        client_b.post(
            "/api/auth/login/",
            data=json.dumps(
                {
                    "identifier": "editor_b@example.com",
                    "password": "EditorB#123",
                }
            ),
            content_type="application/json",
        ).status_code
        == 200
    )

    created = client_a.post(
        "/api/manage/articles/",
        data=json.dumps(
            {"url": "mapu", "article_type": "Entrada", "content": "Versión 1"}
        ),
        content_type="application/json",
    )
    first_id = created.json()["identifier"]

    read_a = client_a.get(f"/api/manage/articles/{first_id}/").json()
    read_b = client_b.get(f"/api/manage/articles/{first_id}/").json()
    assert read_a["version"] == 1
    assert read_b["version"] == 1

    edit_a = client_a.put(
        f"/api/manage/articles/{first_id}/",
        data=json.dumps(
            {"expected_version": read_a["version"], "content": "Edición A"}
        ),
        content_type="application/json",
    )
    assert edit_a.status_code == 200
    assert edit_a.json()["version"] == 2

    edit_b = client_b.put(
        f"/api/manage/articles/{first_id}/",
        data=json.dumps(
            {"expected_version": read_b["version"], "content": "Edición B"}
        ),
        content_type="application/json",
    )
    assert edit_b.status_code == 409
    assert edit_b.json()["latest_article"]["version"] == 2
    assert edit_b.json()["latest_article"]["content"] == "Edición A"
    assert "Edición A" in (tmp_path / f"{first_id}.html").read_text(
        encoding="utf-8"
    )

    second_created = client_b.post(
        "/api/manage/articles/",
        data=json.dumps(
            {
                "url": "mapu",
                "article_type": "Entrada",
                "content": "Segunda acepción",
            }
        ),
        content_type="application/json",
    )
    assert second_created.status_code == 201
    second_id = second_created.json()["identifier"]

    public_shared = Client().get("/api/articles/mapu/")
    assert public_shared.status_code == 200
    assert public_shared.json()["mode"] == "multiple"
    assert len(public_shared.json()["articles"]) == 2

    detail_first = Client().get(f"/api/articles/id/{first_id}/").json()
    detail_second = Client().get(f"/api/articles/id/{second_id}/").json()
    assert detail_first["article"]["content"] == "Edición A"
    assert detail_second["article"]["content"] == "Segunda acepción"
    assert "Segunda acepción" in detail_second["article"]["published_html"]


@pytest.mark.integration
@pytest.mark.django_db
def test_publication_io_failure_rolls_back_db_and_keeps_previous_page(
    client, settings, tmp_path, monkeypatch
):
    settings.PUBLISHED_PAGES_DIR = tmp_path
    ArticleTypeRepository().get_or_create("Entrada")
    UserRepository().create_user_with_role(
        username="pub_err",
        email="pub_err@example.com",
        password="Clave#123",
    )
    assert (
        client.post(
            "/api/auth/login/",
            data=json.dumps(
                {"identifier": "pub_err@example.com", "password": "Clave#123"}
            ),
            content_type="application/json",
        ).status_code
        == 200
    )

    created = client.post(
        "/api/manage/articles/",
        data=json.dumps(
            {
                "url": "wenu",
                "article_type": "Entrada",
                "content": "Versión estable",
            }
        ),
        content_type="application/json",
    )
    article_id = created.json()["identifier"]

    def fail_replace(_src, _dst):
        raise OSError("Disco protegido")

    monkeypatch.setattr(os, "replace", fail_replace)

    failed_put = client.put(
        f"/api/manage/articles/{article_id}/",
        data=json.dumps({"expected_version": 1, "content": "Versión fallida"}),
        content_type="application/json",
    )
    assert failed_put.status_code == 500

    persisted = ArticleRepository().get_by_id(article_id)
    assert persisted.version == 1
    assert persisted.content == "Versión estable"
    page_text = (tmp_path / f"{article_id}.html").read_text(encoding="utf-8")
    assert "Versión estable" in page_text
    assert "Versión fallida" not in page_text
