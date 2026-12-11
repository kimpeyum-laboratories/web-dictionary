"""Servicios de consulta pública de artículos (CU-01)."""

from dataclasses import dataclass

from dictionary.constants import ArticlePrivacyLevel
from dictionary.models import Article
from dictionary.publishing import PagePublisher
from dictionary.repositories import ArticleRepository
from shared.exceptions import ArticleNotFoundError


@dataclass(frozen=True)
class ConsultationResult:
    """Resultado de consultar un artículo o URL compartida."""

    mode: str
    article: Article | None
    articles: tuple[Article, ...]
    published_html: str | None = None
    multimedia: tuple = ()


class ArticleConsultationService:
    """Orquesta la consulta pública desde el repositorio y CT-06."""

    def __init__(
        self,
        article_repo: ArticleRepository | None = None,
        publisher: PagePublisher | None = None,
    ):
        self._article_repo = article_repo or ArticleRepository()
        self._publisher = publisher or PagePublisher()

    def _single_result(self, article: Article) -> ConsultationResult:
        published_html = self._publisher.read_published_page(
            article.identifier
        )
        if published_html is None:
            published_html = self._publisher.render_html(article)
        return ConsultationResult(
            mode="single",
            article=article,
            articles=(article,),
            published_html=published_html,
            multimedia=(),
        )

    def consult_by_url(self, url: str) -> ConsultationResult:
        articles = self._article_repo.find_published_by_url(url)
        if not articles:
            raise ArticleNotFoundError("El artículo no existe")
        if len(articles) > 1:
            return ConsultationResult(
                mode="multiple",
                article=None,
                articles=tuple(articles),
                multimedia=(),
            )
        return self._single_result(articles[0])

    def consult_by_id(self, article_id) -> ConsultationResult:
        article = self._article_repo.get_by_id(article_id)
        if (
            article is None
            or article.privacy_level != ArticlePrivacyLevel.PUBLIC
        ):
            raise ArticleNotFoundError("El artículo no existe")
        return self._single_result(article)
