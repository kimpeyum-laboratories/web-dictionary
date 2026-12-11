"""Servicio de búsqueda insensible a tildes y diéresis (CP-06 / CU-02)."""

from dataclasses import dataclass

from dictionary.models import Article
from dictionary.repositories import ArticleRepository


@dataclass(frozen=True)
class SearchResult:
    """Resultado de una búsqueda de artículos publicados."""

    query: str
    articles: tuple[Article, ...]
    count: int
    message: str | None = None


class ArticleSearchService:
    """Resuelve búsquedas parciales sin distinguir diacríticos."""

    def __init__(self, article_repo: ArticleRepository | None = None):
        self._article_repo = article_repo or ArticleRepository()

    def search(self, pattern: str) -> SearchResult:
        clean_query = (pattern or "").strip()
        if not clean_query:
            return SearchResult(
                query="",
                articles=(),
                count=0,
                message="Debe ingresar un patrón de búsqueda.",
            )

        articles = self._article_repo.search_published(clean_query)
        if not articles:
            return SearchResult(
                query=clean_query,
                articles=(),
                count=0,
                message=f"No hubo coincidencias para '{clean_query}'",
            )

        return SearchResult(
            query=clean_query,
            articles=tuple(articles),
            count=len(articles),
            message=None,
        )
