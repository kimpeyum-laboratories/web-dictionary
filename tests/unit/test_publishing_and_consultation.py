import os
import uuid

import pytest

from dictionary.constants import ArticlePrivacyLevel
from dictionary.publishing import PagePublisher
from dictionary.repositories import ArticleRepository, ArticleTypeRepository
from dictionary.services import ArticleConsultationService, ConsultationResult
from shared.exceptions import ArticleNotFoundError, PublicationError


@pytest.mark.unit
@pytest.mark.django_db
def test_page_publisher_writes_escapes_updates_and_unpublishes(tmp_path):
    type_repo = ArticleTypeRepository()
    repo = ArticleRepository()
    article_type, _ = type_repo.get_or_create("Entrada")
    article = repo.create_article(
        url="rüpü",
        content="ñuke, trarilongko <script>alert(1)</script>",
        article_type=article_type,
    )
    publisher = PagePublisher(base_dir=tmp_path)

    page_path = publisher.publish(article)

    assert page_path == tmp_path / f"{article.identifier}.html"
    assert publisher.exists(article.identifier) is True
    html_text = publisher.read_published_page(article.identifier)
    assert html_text is not None
    assert "rüpü" in html_text
    assert "ñuke, trarilongko" in html_text
    assert "<script>" not in html_text
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html_text

    updated = repo.update_article(
        article.identifier, expected_version=1, content="Versión 2"
    )
    publisher.publish(updated)
    assert "Versión 2" in publisher.read_published_page(article.identifier)

    assert publisher.unpublish(article.identifier) is True
    assert publisher.exists(article.identifier) is False
    assert publisher.read_published_page(article.identifier) is None
    assert publisher.unpublish(article.identifier) is False


@pytest.mark.unit
@pytest.mark.django_db
def test_page_publisher_preserves_previous_version_on_io_error(
    tmp_path, monkeypatch
):
    repo = ArticleRepository()
    article = repo.create_article(url="mapu", content="Versión estable")
    publisher = PagePublisher(base_dir=tmp_path)
    publisher.publish(article)

    updated = repo.update_article(
        article.identifier, expected_version=1, content="Versión rota"
    )

    def fail_replace(_src, _dst):
        raise OSError("Disco lleno")

    monkeypatch.setattr(os, "replace", fail_replace)

    with pytest.raises(PublicationError):
        publisher.publish(updated)

    persisted = publisher.read_published_page(article.identifier)
    assert persisted is not None
    assert "Versión estable" in persisted
    assert "Versión rota" not in persisted


@pytest.mark.unit
@pytest.mark.django_db
def test_consultation_service_handles_single_missing_shared_and_utf8(
    tmp_path,
):
    repo = ArticleRepository()
    publisher = PagePublisher(base_dir=tmp_path)
    service = ArticleConsultationService(
        article_repo=repo, publisher=publisher
    )

    with pytest.raises(ArticleNotFoundError) as exc_missing:
        service.consult_by_url("xyz")
    assert str(exc_missing.value) == "El artículo no existe"

    rupu = repo.create_article(url="rüpü", content="ñuke, trarilongko")
    publisher.publish(rupu)
    single = service.consult_by_url("rüpü")

    assert isinstance(single, ConsultationResult)
    assert single.mode == "single"
    assert single.article == rupu
    assert "rüpü" in (single.published_html or "")
    assert single.multimedia == ()

    first = repo.create_article(url="mapu", content="Tierra")
    second = repo.create_article(url="mapu", content="Territorio")
    publisher.publish(first)
    publisher.publish(second)

    shared = service.consult_by_url("mapu")
    assert shared.mode == "multiple"
    assert shared.article is None
    assert [item.identifier for item in shared.articles] == [
        first.identifier,
        second.identifier,
    ]

    selected = service.consult_by_id(second.identifier)
    assert selected.mode == "single"
    assert selected.article == second

    private_art = repo.create_article(
        url="secreto",
        content="Privado",
        privacy_level=ArticlePrivacyLevel.PRIVATE,
    )
    with pytest.raises(ArticleNotFoundError):
        service.consult_by_id(private_art.identifier)
    with pytest.raises(ArticleNotFoundError):
        service.consult_by_id(uuid.uuid4())
