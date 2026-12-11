"""Publicación de páginas estáticas en CT-06 (CP-09)."""

import html
import os
import uuid
from pathlib import Path

from django.conf import settings

from shared.exceptions import PublicationError


class PagePublisher:
    """Genera, actualiza y retira páginas HTML estáticas de artículos."""

    def __init__(self, base_dir: Path | None = None):
        configured = base_dir or Path(settings.PUBLISHED_PAGES_DIR)
        self._base_dir = Path(configured)

    def _page_path(self, article_id) -> Path:
        safe_id = uuid.UUID(str(article_id))
        return self._base_dir / f"{safe_id}.html"

    def render_html(self, article) -> str:
        safe_url = html.escape(article.url)
        safe_content = html.escape(article.content)
        safe_etymology = html.escape(article.etymology)
        type_name = (
            article.article_type.name if article.article_type else "General"
        )
        safe_type = html.escape(type_name)
        return (
            "<!DOCTYPE html>"
            '<html lang="es">'
            f'<head><meta charset="utf-8"><title>{safe_url}</title></head>'
            "<body>"
            f'<article data-article-id="{html.escape(str(article.identifier))}">'
            f"<h1>{safe_url}</h1>"
            f'<p class="article-type">{safe_type}</p>'
            f'<div class="article-content">{safe_content}</div>'
            f'<p class="article-etymology">{safe_etymology}</p>'
            "</article>"
            "</body></html>"
        )

    def publish(self, article) -> Path:
        target = self._page_path(article.identifier)
        tmp_path = self._base_dir / f"{target.name}.{uuid.uuid4().hex}.tmp"
        rendered = self.render_html(article)
        try:
            self._base_dir.mkdir(parents=True, exist_ok=True)
            tmp_path.write_text(rendered, encoding="utf-8")
            os.replace(tmp_path, target)
        except OSError as exc:
            if tmp_path.exists():
                tmp_path.unlink(missing_ok=True)
            raise PublicationError(
                "No se pudo generar la página publicada."
            ) from exc
        return target

    def unpublish(self, article_id) -> bool:
        target = self._page_path(article_id)
        if not target.exists():
            return False
        target.unlink()
        return True

    def read_published_page(self, article_id) -> str | None:
        target = self._page_path(article_id)
        if not target.exists():
            return None
        return target.read_text(encoding="utf-8")

    def exists(self, article_id) -> bool:
        return self._page_path(article_id).exists()
