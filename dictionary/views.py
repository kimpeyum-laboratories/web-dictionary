"""Vistas y endpoints públicos de consulta del diccionario (CT-01 / CU-01)."""

import html

from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET

from dictionary.search import ArticleSearchService
from dictionary.services import ArticleConsultationService
from shared.exceptions import ArticleNotFoundError
from shared.http import serialize_article


def _html_response(body: str, status: int = 200) -> HttpResponse:
    return HttpResponse(
        body, status=status, content_type="text/html; charset=utf-8"
    )


def _article_list_items(articles) -> str:
    return "".join(
        f'<li><a href="/entry/{html.escape(str(item.identifier))}/">'
        f"{html.escape(item.url)} - {html.escape(item.content[:80])}</a>"
        "</li>"
        for item in articles
    )


def _render_html_page(title: str, heading: str, content: str) -> str:
    return (
        '<!DOCTYPE html><html lang="es"><head><meta charset="utf-8">'
        f"<title>{title}</title></head><body>"
        f"<h1>{heading}</h1>{content}"
        "</body></html>"
    )


def _single_json_response(result) -> JsonResponse:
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
def index(request):
    return render(request, "dictionary/index.html")


@require_GET
def entry(request, id):
    service = ArticleConsultationService()
    try:
        result = service.consult_by_id(id)
    except ArticleNotFoundError as exc:
        return _html_response(str(exc), status=404)
    return _html_response(result.published_html)


@require_GET
def article_by_url(request, url):
    service = ArticleConsultationService()
    try:
        result = service.consult_by_url(url)
    except ArticleNotFoundError as exc:
        return _html_response(str(exc), status=404)
    if result.mode == "multiple":
        safe_url = html.escape(url)
        body = _render_html_page(
            safe_url,
            f"Artículos para {safe_url}",
            f"<ul>{_article_list_items(result.articles)}</ul>",
        )
        return _html_response(body)
    return _html_response(result.published_html)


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
    return _single_json_response(result)


@require_GET
def api_article_by_id(request, article_id):
    service = ArticleConsultationService()
    try:
        result = service.consult_by_id(article_id)
    except ArticleNotFoundError as exc:
        return JsonResponse({"detail": str(exc)}, status=404)
    return _single_json_response(result)


@require_GET
def search(request):
    query = request.GET.get("q", "")
    result = ArticleSearchService().search(query)
    safe_query = html.escape(result.query)
    if result.message:
        content = f"<p>{html.escape(result.message)}</p>"
    else:
        content = f"<ul>{_article_list_items(result.articles)}</ul>"
    body = _render_html_page(
        f"Búsqueda: {safe_query}",
        f"Resultados para {safe_query}",
        content,
    )
    return _html_response(body)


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
