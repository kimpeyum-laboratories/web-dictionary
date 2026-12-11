import uuid

import pytest

from dictionary.constants import ArticlePrivacyLevel
from dictionary.repositories import ArticleRepository, ArticleTypeRepository
from shared.exceptions import (
    ArticleNotFoundError,
    ConcurrentModificationError,
)


@pytest.mark.unit
@pytest.mark.django_db
def test_article_type_repository_crud():
    type_repo = ArticleTypeRepository()

    created, is_new = type_repo.get_or_create(
        "Entrada léxica", required_fields=["definicion"]
    )
    existing, is_new_again = type_repo.get_or_create("Entrada léxica")

    assert is_new is True
    assert is_new_again is False
    assert existing.identifier == created.identifier
    assert type_repo.get_by_name("Entrada léxica") == created
    assert type_repo.get_by_name("Inexistente") is None
    assert [item.name for item in type_repo.list_all()] == ["Entrada léxica"]


@pytest.mark.unit
@pytest.mark.django_db
def test_create_article_persists_utf8_entry_and_search_text():
    type_repo = ArticleTypeRepository()
    repo = ArticleRepository()
    article_type, _ = type_repo.get_or_create("Entrada léxica")

    article = repo.create_article(
        url="rüpü",
        content="ñuke, trarilongko",
        article_type=article_type,
        written_form="rüpü",
    )

    assert isinstance(article.identifier, uuid.UUID)
    assert article.version == 1
    assert article.url == "rüpü"
    assert article.content == "ñuke, trarilongko"
    assert article.article_type == article_type
    assert "rupu" in article.normalized_search_text
    assert "ñuke" in article.normalized_search_text

    written = article.entry.written_as.first()
    assert written is not None
    assert written.written_form == "rüpü"
    assert written.script.code == "unificado"
    assert article.entry.language.code == "arn"


@pytest.mark.unit
@pytest.mark.django_db
def test_find_published_by_url_supports_shared_urls_and_excludes_private():
    repo = ArticleRepository()
    first = repo.create_article(url="mapu", content="Tierra")
    second = repo.create_article(url="mapu", content="Territorio")
    repo.create_article(
        url="mapu",
        content="Borrador privado",
        privacy_level=ArticlePrivacyLevel.PRIVATE,
    )

    found = repo.find_published_by_url("mapu")

    assert [item.identifier for item in found] == [
        first.identifier,
        second.identifier,
    ]
    assert repo.find_published_by_url("xyz") == []


@pytest.mark.unit
@pytest.mark.django_db
def test_search_published_ignores_diacritics_and_excludes_private():
    repo = ArticleRepository()
    rupu = repo.create_article(url="rüpü", content="Camino")
    a1 = repo.create_article(url="mapudungun", content="Idioma")
    a2 = repo.create_article(url="mapun", content="Hablar")
    a3 = repo.create_article(url="mapuche", content="Gente de la tierra")
    repo.create_article(
        url="mapu-privado",
        content="No visible",
        privacy_level=ArticlePrivacyLevel.PRIVATE,
    )

    assert [item.identifier for item in repo.search_published("rupu")] == [
        rupu.identifier
    ]
    mapu_urls = [item.url for item in repo.search_published("mapu")]
    assert set(mapu_urls) == {"mapudungun", "mapun", "mapuche"}
    assert repo.search_published("   ") == []


@pytest.mark.unit
@pytest.mark.django_db
def test_update_article_increments_version_and_detects_concurrency():
    type_repo = ArticleTypeRepository()
    repo = ArticleRepository()
    type_a, _ = type_repo.get_or_create("Sustantivo")
    type_b, _ = type_repo.get_or_create("Verbo")

    article = repo.create_article(
        url="mapu", content="Tierra", article_type=type_a
    )
    updated = repo.update_article(
        article.identifier,
        expected_version=1,
        url="mapu-nuevo",
        content="Territorio ancestral",
        article_type=type_b,
        etymology="mapu",
    )

    assert updated.version == 2
    assert updated.url == "mapu-nuevo"
    assert updated.content == "Territorio ancestral"
    assert updated.article_type == type_b
    assert "territorio ancestral" in updated.normalized_search_text

    with pytest.raises(ConcurrentModificationError) as exc_info:
        repo.update_article(
            article.identifier,
            expected_version=1,
            content="Sobrescritura obsoleta",
        )

    assert exc_info.value.latest_article is not None
    assert exc_info.value.latest_article.version == 2
    assert repo.get_by_id(article.identifier).content == "Territorio ancestral"


@pytest.mark.unit
@pytest.mark.django_db
def test_update_and_delete_raise_not_found_when_missing():
    repo = ArticleRepository()
    missing_id = uuid.uuid4()

    with pytest.raises(ArticleNotFoundError):
        repo.update_article(missing_id, expected_version=1, content="Nuevo")

    article = repo.create_article(url="wenu", content="Cielo")
    deleted = repo.delete_article(article.identifier)

    assert deleted.identifier == article.identifier
    assert repo.get_by_id(article.identifier) is None

    with pytest.raises(ArticleNotFoundError):
        repo.delete_article(article.identifier)
