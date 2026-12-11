import json

import pytest

from dictionary.constants import ArticlePrivacyLevel
from dictionary.repositories import ArticleRepository, ArticleTypeRepository
from registration.repositories import UserRepository


@pytest.mark.integration
@pytest.mark.django_db
def test_search_index_stays_synchronized_across_create_edit_and_delete(
    client, settings, tmp_path
):
    settings.PUBLISHED_PAGES_DIR = tmp_path
    ArticleTypeRepository().get_or_create("Entrada")
    UserRepository().create_user_with_role(
        username="search_ed",
        email="search_ed@example.com",
        password="Clave#123",
    )
    assert (
        client.post(
            "/api/auth/login/",
            data=json.dumps(
                {
                    "identifier": "search_ed@example.com",
                    "password": "Clave#123",
                }
            ),
            content_type="application/json",
        ).status_code
        == 200
    )

    created_ids = {}
    for url, content in (
        ("rüpü", "Sendero"),
        ("mapudungun", "Idioma"),
        ("mapun", "Hablar"),
        ("mapuche", "Pueblo"),
    ):
        resp = client.post(
            "/api/manage/articles/",
            data=json.dumps(
                {
                    "url": url,
                    "article_type": "Entrada",
                    "content": content,
                }
            ),
            content_type="application/json",
        )
        assert resp.status_code == 201
        created_ids[url] = resp.json()["identifier"]

    ArticleRepository().create_article(
        url="mapu-oculto",
        content="Privado",
        privacy_level=ArticlePrivacyLevel.PRIVATE,
    )

    rupu_search = client.get("/api/search/?q=rupu")
    assert rupu_search.status_code == 200
    assert rupu_search.json()["count"] == 1
    assert rupu_search.json()["articles"][0]["url"] == "rüpü"

    mapu_search = client.get("/api/search/?q=mapu")
    assert mapu_search.status_code == 200
    assert mapu_search.json()["count"] == 3
    assert {item["url"] for item in mapu_search.json()["articles"]} == {
        "mapudungun",
        "mapun",
        "mapuche",
    }

    edit_resp = client.put(
        f"/api/manage/articles/{created_ids['rüpü']}/",
        data=json.dumps(
            {"expected_version": 1, "content": "Sendero küme mongen"}
        ),
        content_type="application/json",
    )
    assert edit_resp.status_code == 200

    kume_search = client.get("/api/search/?q=kume")
    assert kume_search.status_code == 200
    assert kume_search.json()["count"] == 1
    assert kume_search.json()["articles"][0]["url"] == "rüpü"

    del_resp = client.delete(
        f"/api/manage/articles/{created_ids['mapun']}/",
        data=json.dumps({"confirmed": True}),
        content_type="application/json",
    )
    assert del_resp.status_code == 200

    after_delete = client.get("/api/search/?q=mapu")
    assert after_delete.status_code == 200
    assert after_delete.json()["count"] == 2
    assert {item["url"] for item in after_delete.json()["articles"]} == {
        "mapudungun",
        "mapuche",
    }


@pytest.mark.integration
@pytest.mark.django_db
def test_search_handles_unicode_diacritics_and_no_matches_notice(
    client, settings, tmp_path
):
    settings.PUBLISHED_PAGES_DIR = tmp_path
    ArticleTypeRepository().get_or_create("Entrada")
    UserRepository().create_user_with_role(
        username="search_utf8",
        email="search_utf8@example.com",
        password="Clave#123",
    )
    assert (
        client.post(
            "/api/auth/login/",
            data=json.dumps(
                {
                    "identifier": "search_utf8@example.com",
                    "password": "Clave#123",
                }
            ),
            content_type="application/json",
        ).status_code
        == 200
    )

    for url, content in (
        ("rüpü", "ñuke, küme"),
        ("mapudungún", "Lengua originaria"),
    ):
        assert (
            client.post(
                "/api/manage/articles/",
                data=json.dumps(
                    {
                        "url": url,
                        "article_type": "Entrada",
                        "content": content,
                    }
                ),
                content_type="application/json",
            ).status_code
            == 201
        )

    upper_rupu = client.get("/api/search/?q=RÜPÜ").json()
    assert upper_rupu["count"] == 1
    assert upper_rupu["articles"][0]["url"] == "rüpü"
    assert upper_rupu["articles"][0]["content"] == "ñuke, küme"

    plain_mapu = client.get("/api/search/?q=mapudungun").json()
    assert plain_mapu["count"] == 1
    assert plain_mapu["articles"][0]["url"] == "mapudungún"

    enye_match = client.get("/api/search/?q=ñuke").json()
    assert enye_match["count"] == 1
    assert enye_match["articles"][0]["url"] == "rüpü"

    none_match = client.get("/api/search/?q=zzz").json()
    assert none_match["count"] == 0
    assert none_match["message"] == "No hubo coincidencias para 'zzz'"
