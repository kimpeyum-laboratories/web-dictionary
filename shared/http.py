"""Utilidades HTTP compartidas para vistas JSON y serialización."""

import json

from django.http import JsonResponse


def parse_json_body(request) -> tuple[dict | None, JsonResponse | None]:
    """Parsea el cuerpo JSON como diccionario o retorna respuesta 400."""
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return None, JsonResponse({"detail": "JSON inválido."}, status=400)
    if not isinstance(payload, dict):
        return None, JsonResponse(
            {"detail": "Cuerpo JSON inválido."}, status=400
        )
    return payload, None


def serialize_article(
    article,
    *,
    published_html: str | None = None,
    multimedia: list | None = None,
) -> dict:
    """Serializa un artículo a su representación JSON estable."""
    data = {
        "identifier": str(article.identifier),
        "url": article.url,
        "article_type": (
            article.article_type.name if article.article_type else None
        ),
        "content": article.content,
        "etymology": article.etymology,
        "version": article.version,
    }
    if published_html is not None:
        data["published_html"] = published_html
    if multimedia is not None:
        data["multimedia"] = multimedia
    return data
