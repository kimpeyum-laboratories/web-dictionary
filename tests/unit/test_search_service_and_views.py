import pytest

from dictionary.constants import ArticlePrivacyLevel
from dictionary.repositories import ArticleRepository
from dictionary.search import ArticleSearchService, SearchResult


@pytest.mark.unit
@pytest.mark.django_db
def test_search_service_partial_exact_empty_and_diacritics():
    repo = ArticleRepository()
    repo.create_article(url="mapudungun", content="Idioma del pueblo mapuche")
    repo.create_article(url="mapun", content="Hablar la lengua")
    repo.create_article(url="mapuche", content="Gente de la tierra")
    repo.create_article(url="rüpü", content="Camino o sendero")
    repo.create_article(url="wenu", content="Espacio sagrado superior")
    repo.create_article(
        url="mapu-privado",
        content="No visible en búsqueda pública",
        privacy_level=ArticlePrivacyLevel.PRIVATE,
    )

    service = ArticleSearchService(article_repo=repo)

    partial = service.search("mapu")
    assert isinstance(partial, SearchResult)
    assert partial.count == 3
    assert partial.message is None
    assert {item.url for item in partial.articles} == {
        "mapudungun",
        "mapun",
        "mapuche",
    }

    exact = service.search("mapuche")
    assert exact.count == 1
    assert exact.articles[0].url == "mapuche"

    beyond_limit = service.search("mapuchee")
    assert beyond_limit.count == 0
    assert beyond_limit.message == "No hubo coincidencias para 'mapuchee'"

    no_match = service.search("zzz")
    assert no_match.count == 0
    assert no_match.message == "No hubo coincidencias para 'zzz'"

    by_keyword = service.search("sendero")
    assert [item.url for item in by_keyword.articles] == ["rüpü"]

    assert [item.url for item in service.search("rupu").articles] == ["rüpü"]
    assert [item.url for item in service.search("RÜPÜ").articles] == ["rüpü"]

    empty = service.search("   ")
    assert empty.count == 0
    assert empty.message == "Debe ingresar un patrón de búsqueda."


@pytest.mark.unit
@pytest.mark.django_db
def test_public_search_endpoints_return_json_and_escaped_html(client):
    repo = ArticleRepository()
    repo.create_article(url="mapudungun", content="Idioma")
    repo.create_article(url="mapun", content="Hablar")
    repo.create_article(url="mapuche", content="Pueblo")
    repo.create_article(url="rüpü", content="Camino")

    api_partial = client.get("/api/search/?q=mapu")
    assert api_partial.status_code == 200
    partial_data = api_partial.json()
    assert partial_data["count"] == 3
    assert partial_data["message"] is None
    assert {item["url"] for item in partial_data["articles"]} == {
        "mapudungun",
        "mapun",
        "mapuche",
    }

    api_diacritics = client.get("/api/search/?q=rupu")
    assert api_diacritics.status_code == 200
    assert api_diacritics.json()["articles"][0]["url"] == "rüpü"

    api_none = client.get("/api/search/?q=zzz")
    assert api_none.status_code == 200
    assert api_none.json()["count"] == 0
    assert api_none.json()["message"] == "No hubo coincidencias para 'zzz'"

    html_ok = client.get("/search/?q=rupu")
    assert html_ok.status_code == 200
    assert "rüpü" in html_ok.content.decode("utf-8")

    html_xss = client.get("/search/?q=<script>x</script>")
    assert html_xss.status_code == 200
    body = html_xss.content.decode("utf-8")
    assert "<script>" not in body
    assert "&lt;script&gt;x&lt;/script&gt;" in body
