import json
import uuid

import pytest

from dictionary.repositories import ArticleRepository, ArticleTypeRepository
from registration.models import UserRole
from registration.repositories import UserRepository


@pytest.mark.unit
@pytest.mark.django_db
def test_public_article_endpoints_cover_single_missing_shared_and_utf8(
    client, settings, tmp_path
):
    settings.PUBLISHED_PAGES_DIR = tmp_path
    repo = ArticleRepository()
    type_repo = ArticleTypeRepository()
    art_type, _ = type_repo.get_or_create("Entrada")

    assert client.get("/").status_code == 200
    missing_api = client.get("/api/articles/xyz/")
    assert missing_api.status_code == 404
    assert missing_api.json()["detail"] == "El artículo no existe"

    missing_html = client.get("/articles/xyz/")
    assert missing_html.status_code == 404
    assert "El artículo no existe" in missing_html.content.decode("utf-8")

    rupu = repo.create_article(
        url="rüpü",
        content="ñuke, trarilongko",
        article_type=art_type,
    )
    rupu_resp = client.get("/api/articles/rüpü/")
    assert rupu_resp.status_code == 200
    rupu_data = rupu_resp.json()
    assert rupu_data["mode"] == "single"
    assert rupu_data["article"]["url"] == "rüpü"
    assert rupu_data["article"]["content"] == "ñuke, trarilongko"
    assert rupu_data["article"]["multimedia"] == []

    first = repo.create_article(url="mapu", content="Tierra")
    second = repo.create_article(url="mapu", content="Territorio")

    shared_resp = client.get("/api/articles/mapu/")
    assert shared_resp.status_code == 200
    shared_data = shared_resp.json()
    assert shared_data["mode"] == "multiple"
    assert len(shared_data["articles"]) == 2
    assert client.get("/articles/mapu/").status_code == 200

    by_id = client.get(f"/api/articles/id/{first.identifier}/")
    assert by_id.status_code == 200
    assert by_id.json()["article"]["content"] == "Tierra"
    assert client.get(f"/entry/{second.identifier}/").status_code == 200
    assert client.get(f"/entry/{uuid.uuid4()}/").status_code == 404


@pytest.mark.unit
@pytest.mark.django_db
def test_manage_article_endpoints_lifecycle_auth_and_concurrency(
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

    assert client.get("/api/manage/articles/form/").status_code == 401
    assert (
        client.post(
            "/api/manage/articles/",
            data=json.dumps({"url": "mapu"}),
            content_type="application/json",
        ).status_code
        == 401
    )

    client.force_login(editor)
    form_resp = client.get("/api/manage/articles/form/")
    assert form_resp.status_code == 200
    assert form_resp.json()["article_types"][0]["name"] == "Entrada"

    bad_create = client.post(
        "/api/manage/articles/",
        data=json.dumps({"url": "", "article_type": "Entrada", "content": ""}),
        content_type="application/json",
    )
    assert bad_create.status_code == 400
    assert "url" in bad_create.json()["field_errors"]

    create_resp = client.post(
        "/api/manage/articles/",
        data=json.dumps(
            {
                "url": "mapu",
                "article_type": "Entrada",
                "content": "Tierra mapuche",
            }
        ),
        content_type="application/json",
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    assert created["version"] == 1
    article_id = created["identifier"]

    public_resp = client.get("/api/articles/mapu/")
    assert public_resp.status_code == 200
    assert public_resp.json()["article"]["content"] == "Tierra mapuche"

    detail_resp = client.get(f"/api/manage/articles/{article_id}/")
    assert detail_resp.status_code == 200
    assert detail_resp.json()["version"] == 1

    edit_resp = client.put(
        f"/api/manage/articles/{article_id}/",
        data=json.dumps(
            {"expected_version": 1, "content": "Tierra actualizada"}
        ),
        content_type="application/json",
    )
    assert edit_resp.status_code == 200
    assert edit_resp.json()["version"] == 2
    assert (
        client.get("/api/articles/mapu/").json()["article"]["content"]
        == "Tierra actualizada"
    )

    conflict_resp = client.put(
        f"/api/manage/articles/{article_id}/",
        data=json.dumps({"expected_version": 1, "content": "Obsoleto"}),
        content_type="application/json",
    )
    assert conflict_resp.status_code == 409
    assert conflict_resp.json()["latest_article"]["version"] == 2

    unconfirmed_del = client.delete(
        f"/api/manage/articles/{article_id}/",
        data=json.dumps({"confirmed": False}),
        content_type="application/json",
    )
    assert unconfirmed_del.status_code == 400

    del_resp = client.delete(
        f"/api/manage/articles/{article_id}/",
        data=json.dumps({"confirmed": True}),
        content_type="application/json",
    )
    assert del_resp.status_code == 200
    assert del_resp.json()["confirmed"] is True
    assert client.get("/api/articles/mapu/").status_code == 404

    missing_edit = client.put(
        f"/api/manage/articles/{article_id}/",
        data=json.dumps({"expected_version": 2, "content": "Tarde"}),
        content_type="application/json",
    )
    assert missing_edit.status_code == 404
    assert missing_edit.json()["detail"] == "El artículo fue eliminado."

    second_del = client.delete(
        f"/api/manage/articles/{article_id}/",
        data=json.dumps({"confirmed": True}),
        content_type="application/json",
    )
    assert second_del.status_code == 404
    assert second_del.json()["detail"] == "El artículo ya fue eliminado."
