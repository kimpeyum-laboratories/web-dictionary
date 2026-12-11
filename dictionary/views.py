"""Vistas y endpoints públicos de consulta del diccionario (CT-01 / CU-01)."""

import html

from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET

from dictionary.search import ArticleSearchService
from dictionary.services import ArticleConsultationService
from shared.exceptions import ArticleNotFoundError
from shared.http import serialize_article


def _render_multiple_html(url: str, articles) -> str:
    safe_url = html.escape(url)
    items = "".join(
        f'<li><a href="/entry/{html.escape(str(item.identifier))}/">'
        f"{html.escape(item.url)} - {html.escape(item.content[:80])}</a></li>"
        for item in articles
    )
    return (
        '<!DOCTYPE html><html lang="es"><head><meta charset="utf-8">'
        f"<title>{safe_url}</title></head><body>"
        f"<h1>Artículos para {safe_url}</h1><ul>{items}</ul>"
        "</body></html>"
    )


@require_GET
def index(request):
    return render(request, "dictionary/index.html")


@require_GET
def entry(request, id):
    service = ArticleConsultationService()
    try:
        result = service.consult_by_id(id)
    except ArticleNotFoundError as exc:
        return HttpResponse(
            str(exc), status=404, content_type="text/html; charset=utf-8"
        )
    return HttpResponse(
        result.published_html,
        status=200,
        content_type="text/html; charset=utf-8",
    )


@require_GET
def article_by_url(request, url):
    service = ArticleConsultationService()
    try:
        result = service.consult_by_url(url)
    except ArticleNotFoundError as exc:
        return HttpResponse(
            str(exc), status=404, content_type="text/html; charset=utf-8"
        )
    if result.mode == "multiple":
        body = _render_multiple_html(url, result.articles)
        return HttpResponse(
            body, status=200, content_type="text/html; charset=utf-8"
        )
    return HttpResponse(
        result.published_html,
        status=200,
        content_type="text/html; charset=utf-8",
    )


@require_GET
def api_article_by_url(request, url):
    service = ArticleConsultationService()
    try:
        result = service.consult_by_url(url)
    except ArticleNotFoundError as exc:
        return JsonResponse({"detail": str(exc)}, status=404)

    if result.mode == "multiple":
        return JsonResponse(
            {
                "mode": "multiple",
                "articles": [
                    serialize_article(item) for item in result.articles
                ],
            },
            status=200,
        )
    return JsonResponse(
        {
            "mode": "single",
            "article": serialize_article(
                result.article,
                published_html=result.published_html,
                multimedia=list(result.multimedia),
            ),
        },
        status=200,
    )


@require_GET
def api_article_by_id(request, article_id):
    service = ArticleConsultationService()
    try:
        result = service.consult_by_id(article_id)
    except ArticleNotFoundError as exc:
        return JsonResponse({"detail": str(exc)}, status=404)

    return JsonResponse(
        {
            "mode": "single",
            "article": serialize_article(
                result.article,
                published_html=result.published_html,
                multimedia=list(result.multimedia),
            ),
        },
        status=200,
    )


def _render_search_html(result) -> str:
    safe_query = html.escape(result.query)
    if result.message:
        content = f"<p>{html.escape(result.message)}</p>"
    else:
        items = "".join(
            f'<li><a href="/entry/{html.escape(str(item.identifier))}/">'
            f"{html.escape(item.url)} - {html.escape(item.content[:80])}</a>"
            "</li>"
            for item in result.articles
        )
        content = f"<ul>{items}</ul>"
    return (
        '<!DOCTYPE html><html lang="es"><head><meta charset="utf-8">'
        f"<title>Búsqueda: {safe_query}</title></head><body>"
        f"<h1>Resultados para {safe_query}</h1>{content}"
        "</body></html>"
    )


@require_GET
def search(request):
    query = request.GET.get("q", "")
    result = ArticleSearchService().search(query)
    return HttpResponse(
        _render_search_html(result),
        status=200,
        content_type="text/html; charset=utf-8",
    )


@require_GET
def api_search(request):
    query = request.GET.get("q", "")
    result = ArticleSearchService().search(query)
    return JsonResponse(
        {
            "query": result.query,
            "count": result.count,
            "articles": [serialize_article(item) for item in result.articles],
            "message": result.message,
        },
        status=200,
    )
