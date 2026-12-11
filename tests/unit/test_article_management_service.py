import pytest
from django.contrib.auth.models import AnonymousUser

from dictionary.publishing import PagePublisher
from dictionary.repositories import ArticleRepository, ArticleTypeRepository
from manage.services import ArticleManagementService
from registration.models import ActivityLog, UserRole
from registration.repositories import UserRepository
from shared.exceptions import (
    ArticleNotFoundError,
    AuthorizationError,
    ConcurrentModificationError,
    PublicationError,
    ValidationError,
)


def _make_service(tmp_path):
    return ArticleManagementService(
        article_repo=ArticleRepository(),
        type_repo=ArticleTypeRepository(),
        publisher=PagePublisher(base_dir=tmp_path),
    )


@pytest.mark.unit
@pytest.mark.django_db
def test_create_article_persists_publishes_logs_and_checks_permissions(
    tmp_path,
):
    user_repo = UserRepository()
    editor = user_repo.create_user_with_role(
        username="ed1",
        email="ed1@example.com",
        password="Clave#123",
        role=UserRole.EDITOR,
    )
    admin = user_repo.create_user_with_role(
        username="adm1",
        email="adm1@example.com",
        password="Clave#123",
        role=UserRole.ADMIN,
    )
    ArticleTypeRepository().get_or_create("Entrada")
    publisher = PagePublisher(base_dir=tmp_path)
    service = ArticleManagementService(publisher=publisher)

    metadata = service.get_edit_form_metadata(editor)
    assert [t["name"] for t in metadata["article_types"]] == ["Entrada"]

    created = service.create_article(
        editor,
        url="rüpü",
        article_type_name="Entrada",
        content="ñuke, trarilongko",
    )

    assert created.version == 1
    assert created.url == "rüpü"
    assert created.content == "ñuke, trarilongko"
    assert publisher.exists(created.identifier) is True
    assert ActivityLog.objects.filter(
        actor=editor,
        action="create_article",
        target_id=str(created.identifier),
    ).exists()

    admin_created = service.create_article(
        admin,
        url="mapu",
        article_type_name="Entrada",
        content="Tierra",
    )
    assert publisher.exists(admin_created.identifier) is True

    with pytest.raises(AuthorizationError):
        service.create_article(
            AnonymousUser(),
            url="wenu",
            article_type_name="Entrada",
            content="Cielo",
        )


@pytest.mark.unit
@pytest.mark.django_db
def test_create_article_validates_fields_and_type_structure(tmp_path):
    editor = UserRepository().create_user_with_role(
        username="ed2",
        email="ed2@example.com",
        password="Clave#123",
    )
    ArticleTypeRepository().get_or_create(
        "Entrada completa", required_fields=["etymology"]
    )
    service = _make_service(tmp_path)

    with pytest.raises(ValidationError) as exc_empty:
        service.create_article(
            editor, url="", article_type_name="", content=""
        )
    assert "url" in exc_empty.value.field_errors
    assert "article_type" in exc_empty.value.field_errors
    assert "content" in exc_empty.value.field_errors

    with pytest.raises(ValidationError) as exc_type:
        service.create_article(
            editor,
            url="mapu",
            article_type_name="NoExiste",
            content="Tierra",
        )
    assert "article_type" in exc_type.value.field_errors

    with pytest.raises(ValidationError) as exc_required:
        service.create_article(
            editor,
            url="mapu",
            article_type_name="Entrada completa",
            content="Tierra",
            etymology="",
        )
    assert "etymology" in exc_required.value.field_errors


@pytest.mark.unit
@pytest.mark.django_db
def test_edit_article_handles_concurrency_deletion_and_publish_rollback(
    tmp_path, monkeypatch
):
    editor = UserRepository().create_user_with_role(
        username="ed3",
        email="ed3@example.com",
        password="Clave#123",
    )
    ArticleTypeRepository().get_or_create("Entrada")
    publisher = PagePublisher(base_dir=tmp_path)
    repo = ArticleRepository()
    service = ArticleManagementService(article_repo=repo, publisher=publisher)

    article = service.create_article(
        editor, url="mapu", article_type_name="Entrada", content="Inicial"
    )
    updated = service.edit_article(
        editor,
        article.identifier,
        expected_version=1,
        content="Actualizado",
    )
    assert updated.version == 2
    assert "Actualizado" in publisher.read_published_page(article.identifier)
    assert ActivityLog.objects.filter(
        actor=editor, action="edit_article", target_id=str(article.identifier)
    ).exists()

    with pytest.raises(ConcurrentModificationError) as exc_conc:
        service.edit_article(
            editor,
            article.identifier,
            expected_version=1,
            content="Cambio obsoleto",
        )
    assert exc_conc.value.latest_article.version == 2
    assert repo.get_by_id(article.identifier).content == "Actualizado"

    def fail_publish(_art):
        raise PublicationError("Fallo IO")

    monkeypatch.setattr(publisher, "publish", fail_publish)
    with pytest.raises(PublicationError):
        service.edit_article(
            editor,
            article.identifier,
            expected_version=2,
            content="No debe guardarse",
        )
    persisted = repo.get_by_id(article.identifier)
    assert persisted.version == 2
    assert persisted.content == "Actualizado"
    assert "Actualizado" in publisher.read_published_page(article.identifier)

    monkeypatch.undo()
    service.delete_article(editor, article.identifier, confirmed=True)
    with pytest.raises(ArticleNotFoundError) as exc_deleted:
        service.edit_article(
            editor,
            article.identifier,
            expected_version=2,
            content="Tarde",
        )
    assert str(exc_deleted.value) == "El artículo fue eliminado."


@pytest.mark.unit
@pytest.mark.django_db
def test_delete_article_requires_confirmation_and_removes_page(tmp_path):
    editor = UserRepository().create_user_with_role(
        username="ed4",
        email="ed4@example.com",
        password="Clave#123",
    )
    ArticleTypeRepository().get_or_create("Entrada")
    publisher = PagePublisher(base_dir=tmp_path)
    repo = ArticleRepository()
    service = ArticleManagementService(article_repo=repo, publisher=publisher)

    article = service.create_article(
        editor, url="mapu", article_type_name="Entrada", content="Tierra"
    )

    with pytest.raises(ValidationError):
        service.delete_article(editor, article.identifier, confirmed=False)
    assert repo.get_by_id(article.identifier) is not None
    assert publisher.exists(article.identifier) is True

    service.delete_article(editor, article.identifier, confirmed=True)
    assert repo.get_by_id(article.identifier) is None
    assert publisher.exists(article.identifier) is False
    assert ActivityLog.objects.filter(
        actor=editor,
        action="delete_article",
        target_id=str(article.identifier),
    ).exists()

    with pytest.raises(ArticleNotFoundError) as exc_again:
        service.delete_article(editor, article.identifier, confirmed=True)
    assert str(exc_again.value) == "El artículo ya fue eliminado."
