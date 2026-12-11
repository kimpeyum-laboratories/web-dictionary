"""Servicios de gestión de artículos para editores y administradores (CP-04)."""

from django.db import transaction

from dictionary.constants import ArticlePrivacyLevel
from dictionary.models import Article, ArticleType
from dictionary.publishing import PagePublisher
from dictionary.repositories import ArticleRepository, ArticleTypeRepository
from registration.models import UserRole
from registration.permissions import assert_has_role
from registration.repositories import ActivityLogRepository
from shared.exceptions import ArticleNotFoundError, ValidationError


class ArticleManagementService:
    """Lógica de creación, edición con concurrencia y borrado de artículos."""

    def __init__(
        self,
        article_repo: ArticleRepository | None = None,
        type_repo: ArticleTypeRepository | None = None,
        publisher: PagePublisher | None = None,
        activity_repo: ActivityLogRepository | None = None,
    ):
        self._article_repo = article_repo or ArticleRepository()
        self._type_repo = type_repo or ArticleTypeRepository()
        self._publisher = publisher or PagePublisher()
        self._activity_repo = activity_repo or ActivityLogRepository()

    def _validate_required_by_type(
        self,
        article_type: ArticleType,
        values: dict[str, str],
        field_errors: dict[str, str],
    ) -> None:
        for required_field in article_type.required_fields:
            if required_field in values and not values[required_field].strip():
                field_errors[required_field] = (
                    f"El campo '{required_field}' es obligatorio para este tipo."
                )

    def _validate_create_payload(
        self,
        *,
        url: str,
        article_type_name: str,
        content: str,
        etymology: str,
    ) -> ArticleType:
        field_errors: dict[str, str] = {}
        clean_url = (url or "").strip()
        clean_content = (content or "").strip()
        clean_type = (article_type_name or "").strip()

        if not clean_url:
            field_errors["url"] = "La URL es obligatoria."
        if not clean_content:
            field_errors["content"] = "El contenido es obligatorio."

        article_type = None
        if not clean_type:
            field_errors["article_type"] = (
                "El tipo de artículo es obligatorio."
            )
        else:
            article_type = self._type_repo.get_by_name(clean_type)
            if article_type is None:
                field_errors["article_type"] = "El tipo de artículo no existe."

        if article_type is not None:
            self._validate_required_by_type(
                article_type,
                {
                    "url": clean_url,
                    "content": clean_content,
                    "etymology": (etymology or "").strip(),
                },
                field_errors,
            )

        if field_errors:
            raise ValidationError(
                "Datos inválidos o incompletos.",
                field_errors=field_errors,
            )
        return article_type

    def _validate_edit_payload(
        self,
        *,
        url: str | None,
        content: str | None,
        article_type_name: str | None,
    ) -> ArticleType | None:
        field_errors: dict[str, str] = {}
        if url is not None and not url.strip():
            field_errors["url"] = "La URL no puede estar vacía."
        if content is not None and not content.strip():
            field_errors["content"] = "El contenido no puede estar vacío."

        resolved_type = None
        if article_type_name is not None:
            clean_type = article_type_name.strip()
            resolved_type = (
                self._type_repo.get_by_name(clean_type) if clean_type else None
            )
            if resolved_type is None:
                field_errors["article_type"] = "El tipo de artículo no existe."

        if field_errors:
            raise ValidationError(
                "Datos inválidos.",
                field_errors=field_errors,
            )
        return resolved_type

    def get_edit_form_metadata(self, actor) -> dict:
        assert_has_role(actor, (UserRole.EDITOR,))
        return {
            "article_types": [
                {
                    "identifier": str(item.identifier),
                    "name": item.name,
                    "required_fields": list(item.required_fields),
                }
                for item in self._type_repo.list_all()
            ],
            "fields": ["url", "article_type", "content", "etymology"],
        }

    def get_article_for_edit(self, actor, article_id) -> Article:
        assert_has_role(actor, (UserRole.EDITOR,))
        article = self._article_repo.get_by_id(article_id)
        if article is None:
            raise ArticleNotFoundError("El artículo fue eliminado.")
        return article

    def create_article(
        self,
        actor,
        *,
        url: str,
        article_type_name: str,
        content: str,
        etymology: str = "",
        written_form: str | None = None,
        privacy_level: int = ArticlePrivacyLevel.PUBLIC,
    ) -> Article:
        assert_has_role(actor, (UserRole.EDITOR,))
        article_type = self._validate_create_payload(
            url=url,
            article_type_name=article_type_name,
            content=content,
            etymology=etymology,
        )

        with transaction.atomic():
            article = self._article_repo.create_article(
                url=url.strip(),
                content=content,
                article_type=article_type,
                written_form=written_form,
                etymology=etymology,
                privacy_level=privacy_level,
            )
            self._publisher.publish(article)
            self._activity_repo.record(
                actor, "create_article", "Article", str(article.identifier)
            )
            return article

    def edit_article(
        self,
        actor,
        article_id,
        *,
        expected_version: int,
        url: str | None = None,
        content: str | None = None,
        article_type_name: str | None = None,
        etymology: str | None = None,
        privacy_level: int | None = None,
    ) -> Article:
        assert_has_role(actor, (UserRole.EDITOR,))
        resolved_type = self._validate_edit_payload(
            url=url,
            content=content,
            article_type_name=article_type_name,
        )

        with transaction.atomic():
            try:
                updated = self._article_repo.update_article(
                    article_id,
                    expected_version=expected_version,
                    url=url.strip() if url is not None else None,
                    content=content,
                    article_type=resolved_type,
                    etymology=etymology,
                    privacy_level=privacy_level,
                )
            except ArticleNotFoundError as exc:
                raise ArticleNotFoundError(
                    "El artículo fue eliminado."
                ) from exc

            if updated.article_type is not None:
                field_errors: dict[str, str] = {}
                self._validate_required_by_type(
                    updated.article_type,
                    {
                        "url": updated.url,
                        "content": updated.content,
                        "etymology": updated.etymology,
                    },
                    field_errors,
                )
                if field_errors:
                    raise ValidationError(
                        "Datos inválidos.", field_errors=field_errors
                    )

            self._publisher.publish(updated)
            self._activity_repo.record(
                actor, "edit_article", "Article", str(updated.identifier)
            )
            return updated

    def delete_article(
        self,
        actor,
        article_id,
        *,
        confirmed: bool = False,
    ) -> Article:
        assert_has_role(actor, (UserRole.EDITOR,))
        if not confirmed:
            raise ValidationError(
                "Debe confirmar la eliminación.",
                field_errors={"confirmed": "Confirmación requerida."},
            )

        with transaction.atomic():
            deleted = self._article_repo.delete_article(article_id)
            self._publisher.unpublish(deleted.identifier)
            self._activity_repo.record(
                actor, "delete_article", "Article", str(deleted.identifier)
            )
            return deleted
