"""Endpoints autenticados de gestión de artículos (CT-02 / CU-06..08)."""

from django.http import JsonResponse
from django.views.decorators.http import (
    require_GET,
    require_http_methods,
    require_POST,
)

from manage.services import ArticleManagementService
from registration.models import UserRole
from registration.permissions import require_role
from shared.exceptions import (
    ArticleNotFoundError,
    ConcurrentModificationError,
    PublicationError,
    ValidationError,
)
from shared.http import parse_json_body, serialize_article


@require_GET
@require_role(UserRole.EDITOR)
def api_article_form(request):
    metadata = ArticleManagementService().get_edit_form_metadata(request.user)
    return JsonResponse(metadata, status=200)


@require_POST
@require_role(UserRole.EDITOR)
def api_articles_collection(request):
    payload, error_resp = parse_json_body(request)
    if error_resp is not None:
        return error_resp

    service = ArticleManagementService()
    try:
        article = service.create_article(
            request.user,
            url=str(payload.get("url") or ""),
            article_type_name=str(payload.get("article_type") or ""),
            content=str(payload.get("content") or ""),
            etymology=str(payload.get("etymology") or ""),
        )
    except ValidationError as exc:
        return JsonResponse(
            {"detail": str(exc), "field_errors": exc.field_errors},
            status=400,
        )
    except PublicationError as exc:
        return JsonResponse({"detail": str(exc)}, status=500)

    return JsonResponse(serialize_article(article), status=201)


def _handle_get_article(request, article_id):
    service = ArticleManagementService()
    try:
        article = service.get_article_for_edit(request.user, article_id)
    except ArticleNotFoundError as exc:
        return JsonResponse({"detail": str(exc)}, status=404)
    return JsonResponse(serialize_article(article), status=200)


def _handle_put_article(request, article_id):
    payload, error_resp = parse_json_body(request)
    if error_resp is not None:
        return error_resp

    expected_version = payload.get("expected_version")
    if isinstance(expected_version, bool) or not isinstance(
        expected_version, int
    ):
        return JsonResponse(
            {"detail": "Debe indicar expected_version entero."},
            status=400,
        )

    service = ArticleManagementService()
    try:
        updated = service.edit_article(
            request.user,
            article_id,
            expected_version=expected_version,
            url=payload.get("url"),
            content=payload.get("content"),
            article_type_name=payload.get("article_type"),
            etymology=payload.get("etymology"),
        )
    except ArticleNotFoundError as exc:
        return JsonResponse({"detail": str(exc)}, status=404)
    except ConcurrentModificationError as exc:
        return JsonResponse(
            {
                "detail": str(exc),
                "latest_article": serialize_article(exc.latest_article),
            },
            status=409,
        )
    except ValidationError as exc:
        return JsonResponse(
            {"detail": str(exc), "field_errors": exc.field_errors},
            status=400,
        )
    except PublicationError as exc:
        return JsonResponse({"detail": str(exc)}, status=500)

    return JsonResponse(serialize_article(updated), status=200)


def _handle_delete_article(request, article_id):
    confirmed = request.GET.get("confirmed") == "true"
    if request.body:
        payload, error_resp = parse_json_body(request)
        if error_resp is not None:
            return error_resp
        confirmed = payload.get("confirmed") is True

    service = ArticleManagementService()
    try:
        deleted = service.delete_article(
            request.user, article_id, confirmed=confirmed
        )
    except ValidationError as exc:
        return JsonResponse(
            {"detail": str(exc), "field_errors": exc.field_errors},
            status=400,
        )
    except ArticleNotFoundError as exc:
        return JsonResponse({"detail": str(exc)}, status=404)

    return JsonResponse(
        {
            "deleted": True,
            "confirmed": True,
            "identifier": str(deleted.identifier),
        },
        status=200,
    )


@require_http_methods(["GET", "PUT", "DELETE"])
@require_role(UserRole.EDITOR)
def api_article_detail(request, article_id):
    if request.method == "GET":
        return _handle_get_article(request, article_id)
    if request.method == "PUT":
        return _handle_put_article(request, article_id)
    return _handle_delete_article(request, article_id)
