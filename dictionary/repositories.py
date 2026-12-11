"""Repositorios de acceso a datos para artículos y tipos (CP-10)."""

from django.db import transaction

from dictionary.constants import ArticlePrivacyLevel
from dictionary.models import (
    Article,
    ArticleType,
    Entry,
    EntryWrittenForm,
    Language,
    Script,
)
from shared.exceptions import (
    ArticleNotFoundError,
    ConcurrentModificationError,
)
from shared.text import normalize_text


class ArticleTypeRepository:
    """Acceso a datos para tipos de artículo."""

    def get_or_create(
        self, name: str, required_fields=None
    ) -> tuple[ArticleType, bool]:
        return ArticleType.objects.get_or_create(
            name=name,
            defaults={"required_fields": list(required_fields or [])},
        )

    def get_by_name(self, name: str) -> ArticleType | None:
        return ArticleType.objects.filter(name=name).first()

    def list_all(self) -> list[ArticleType]:
        return list(ArticleType.objects.order_by("name"))


class ArticleRepository:
    """Única vía de lectura y escritura para artículos del diccionario."""

    def _build_search_text(
        self,
        url: str,
        written_form: str,
        content: str,
        etymology: str,
    ) -> str:
        raw = " ".join(
            part for part in (url, written_form, content, etymology) if part
        )
        return normalize_text(raw)

    @transaction.atomic
    def create_article(
        self,
        url: str,
        content: str = "",
        article_type: ArticleType | None = None,
        language_code: str = "arn",
        language_glottonym: str = "Mapudungun",
        script_code: str = "unificado",
        written_form: str | None = None,
        etymology: str = "",
        privacy_level: int = ArticlePrivacyLevel.PUBLIC,
    ) -> Article:
        language, _ = Language.objects.get_or_create(
            code=language_code,
            defaults={"glottonym": language_glottonym},
        )
        script, _ = Script.objects.get_or_create(
            code=script_code,
            defaults={"language": language},
        )
        entry = Entry.objects.create(language=language)
        form_value = url if written_form is None else written_form
        if form_value:
            EntryWrittenForm.objects.create(
                entry=entry,
                script=script,
                written_form=form_value,
            )
        normalized = self._build_search_text(
            url, form_value, content, etymology
        )
        return Article.objects.create(
            entry=entry,
            url=url,
            article_type=article_type,
            content=content,
            etymology=etymology,
            normalized_search_text=normalized,
            privacy_level=privacy_level,
            version=1,
        )

    def get_by_id(self, article_id) -> Article | None:
        return (
            Article.objects.select_related("entry", "article_type")
            .filter(identifier=article_id)
            .first()
        )

    def find_published_by_url(self, url: str) -> list[Article]:
        return list(
            Article.objects.select_related("entry", "article_type")
            .filter(url=url, privacy_level=ArticlePrivacyLevel.PUBLIC)
            .order_by("created_at", "identifier")
        )

    def search_published(self, pattern: str) -> list[Article]:
        normalized = normalize_text(pattern)
        if not normalized:
            return []
        return list(
            Article.objects.select_related("entry", "article_type")
            .filter(
                privacy_level=ArticlePrivacyLevel.PUBLIC,
                normalized_search_text__contains=normalized,
            )
            .order_by("url", "created_at")
        )

    @transaction.atomic
    def update_article(
        self,
        article_id,
        expected_version: int,
        *,
        url: str | None = None,
        content: str | None = None,
        article_type: ArticleType | None = None,
        etymology: str | None = None,
        privacy_level: int | None = None,
    ) -> Article:
        article = (
            Article.objects.select_for_update()
            .select_related("entry", "article_type")
            .filter(identifier=article_id)
            .first()
        )
        if article is None:
            raise ArticleNotFoundError("El artículo no existe.")
        if article.version != expected_version:
            raise ConcurrentModificationError(
                "El artículo fue modificado por otro editor.",
                latest_article=article,
            )

        if url is not None:
            article.url = url
        if content is not None:
            article.content = content
        if article_type is not None:
            article.article_type = article_type
        if etymology is not None:
            article.etymology = etymology
        if privacy_level is not None:
            article.privacy_level = privacy_level

        first_form = article.entry.written_as.first()
        written = first_form.written_form if first_form is not None else ""
        article.version += 1
        article.normalized_search_text = self._build_search_text(
            article.url, written, article.content, article.etymology
        )
        article.save()
        return article

    @transaction.atomic
    def delete_article(self, article_id) -> Article:
        article = (
            Article.objects.select_for_update()
            .filter(identifier=article_id)
            .first()
        )
        if article is None:
            raise ArticleNotFoundError("El artículo ya fue eliminado.")
        deleted_snapshot = Article(
            identifier=article.identifier,
            entry=article.entry,
            url=article.url,
            article_type=article.article_type,
            content=article.content,
            etymology=article.etymology,
            normalized_search_text=article.normalized_search_text,
            privacy_level=article.privacy_level,
            version=article.version,
        )
        article.delete()
        return deleted_snapshot
