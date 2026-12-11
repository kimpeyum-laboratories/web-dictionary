"""Pasos BDD (glue code) para CU-01, CU-06, CU-07 y CU-08."""

import json
import uuid

from behave import given, then, when

from dictionary.models import Article
from dictionary.repositories import ArticleRepository, ArticleTypeRepository
from manage.services import ArticleManagementService
from registration.models import UserRole
from registration.repositories import UserRepository


def _ensure_article(url: str, content: str | None = None) -> Article:
    type_repo = ArticleTypeRepository()
    art_type, _ = type_repo.get_or_create("Entrada")
    return ArticleRepository().create_article(
        url=url,
        content=content or f"Contenido inicial de {url}",
        article_type=art_type,
    )


def _get_or_create_other_editor():
    repo = UserRepository()
    other = repo.get_by_identifier("otro_editor@gmail.com")
    if other is None:
        other = repo.create_user_with_role(
            username="otro_editor@gmail.com",
            email="otro_editor@gmail.com",
            password="OtroEditor#2026",
            role=UserRole.EDITOR,
        )
    return other


@given("que el sitio público se encuentra disponible")
def step_public_site_available(context):
    resp = context.test.client.get("/")
    assert resp.status_code == 200


@given('que existe el artículo con URL "{url}"')
def step_article_exists_by_url(context, url):
    context.article = _ensure_article(url, content=f"Definición de {url}")
    context.editing_version = context.article.version


@given('que existe el artículo "{url}"')
def step_article_exists_short(context, url):
    context.article = _ensure_article(url, content=f"Definición de {url}")
    context.editing_version = context.article.version


@given('que no existe un artículo con URL "{url}"')
def step_article_does_not_exist(context, url):
    Article.objects.filter(url=url).delete()


@given('que existen dos artículos distintos con URL "{url}"')
def step_two_articles_share_url(context, url):
    first = _ensure_article(url, content="Acepción 1")
    second = _ensure_article(url, content="Acepción 2")
    context.shared_articles = [first, second]


@given("que la sesión del editor expiró")
def step_editor_session_expired(context):
    context.test.client.logout()


@given('que otro editor eliminó el artículo "{url}" durante la edición')
def step_other_editor_deleted_during_edit(context, url):
    other = _get_or_create_other_editor()
    ArticleManagementService().delete_article(
        other, context.article.identifier, confirmed=True
    )


@given('que otro editor guardó cambios en "{url}" durante la edición')
def step_other_editor_updated_during_edit(context, url):
    other = _get_or_create_other_editor()
    context.concurrent_content = "Edición guardada por otro editor"
    ArticleManagementService().edit_article(
        other,
        context.article.identifier,
        expected_version=context.editing_version,
        content=context.concurrent_content,
    )


@given('que otro editor ya eliminó el artículo "{url}"')
def step_other_editor_already_deleted(context, url):
    other = _get_or_create_other_editor()
    ArticleManagementService().delete_article(
        other, context.article.identifier, confirmed=True
    )


@when('el usuario solicita el artículo "{url}"')
def step_user_requests_article(context, url):
    context.response = context.test.client.get(f"/api/articles/{url}/")


@when('el usuario solicita la URL "{url}"')
def step_user_requests_shared_url(context, url):
    context.response = context.test.client.get(f"/api/articles/{url}/")


@when("el editor selecciona crear artículo")
def step_editor_opens_create_form(context):
    context.response = context.test.client.get("/api/manage/articles/form/")


@when('el editor completa la URL "{url}", el tipo y el contenido, y confirma')
def step_editor_submits_valid_create(context, url):
    context.response = context.test.client.post(
        "/api/manage/articles/",
        data=json.dumps(
            {
                "url": url,
                "article_type": "Entrada",
                "content": "Tierra en mapudungun",
            }
        ),
        content_type="application/json",
    )


@when("el editor confirma la creación sin indicar la URL")
def step_editor_submits_missing_url(context):
    context.before_count = Article.objects.count()
    context.response = context.test.client.post(
        "/api/manage/articles/",
        data=json.dumps(
            {
                "url": "",
                "article_type": "Entrada",
                "content": "Sin URL",
            }
        ),
        content_type="application/json",
    )


@when('el editor confirma la creación del artículo "{url}"')
def step_editor_submits_create_for_url(context, url):
    context.before_count = Article.objects.count()
    context.response = context.test.client.post(
        "/api/manage/articles/",
        data=json.dumps(
            {
                "url": url,
                "article_type": "Entrada",
                "content": "Contenido de prueba",
            }
        ),
        content_type="application/json",
    )


@when('el editor crea el artículo "{url}" con el contenido "{content}"')
def step_editor_creates_with_content(context, url, content):
    context.response = context.test.client.post(
        "/api/manage/articles/",
        data=json.dumps(
            {
                "url": url,
                "article_type": "Entrada",
                "content": content,
            }
        ),
        content_type="application/json",
    )


@when('el editor modifica el contenido de "{url}" y confirma')
def step_editor_modifies_and_confirms(context, url):
    context.updated_content = f"Contenido actualizado de {url}"
    context.response = context.test.client.put(
        f"/api/manage/articles/{context.article.identifier}/",
        data=json.dumps(
            {
                "expected_version": context.editing_version,
                "content": context.updated_content,
            }
        ),
        content_type="application/json",
    )


@when("el editor confirma los cambios")
@when("el editor confirma sus cambios")
def step_editor_confirms_stale_changes(context):
    context.response = context.test.client.put(
        f"/api/manage/articles/{context.article.identifier}/",
        data=json.dumps(
            {
                "expected_version": context.editing_version,
                "content": "Mi cambio local",
            }
        ),
        content_type="application/json",
    )


@when('el editor selecciona eliminar el artículo "{url}" y confirma')
def step_editor_deletes_confirmed(context, url):
    context.response = context.test.client.delete(
        f"/api/manage/articles/{context.article.identifier}/",
        data=json.dumps({"confirmed": True}),
        content_type="application/json",
    )


@when('el editor solicita eliminar el artículo "{url}" sin confirmar')
def step_editor_deletes_without_confirmation(context, url):
    context.response = context.test.client.delete(
        f"/api/manage/articles/{context.article.identifier}/",
        data=json.dumps({"confirmed": False}),
        content_type="application/json",
    )


@then('el sistema presenta el contenido del artículo "{url}"')
def step_assert_article_content_presented(context, url):
    assert context.response.status_code == 200
    payload = context.response.json()
    assert payload["mode"] == "single"
    assert payload["article"]["url"] == url
    assert payload["article"]["content"]


@then("presenta los recursos multimedia asociados al artículo")
def step_assert_multimedia_field_present(context):
    payload = context.response.json()
    assert "multimedia" in payload["article"]


@then('el sistema presenta el listado de los artículos asociados a "{url}"')
def step_assert_shared_list_presented(context, url):
    assert context.response.status_code == 200
    payload = context.response.json()
    assert payload["mode"] == "multiple"
    assert len(payload["articles"]) == 2
    assert all(item["url"] == url for item in payload["articles"])


@then("al seleccionar uno de ellos presenta su contenido")
def step_select_one_shared_article(context):
    first_id = context.response.json()["articles"][0]["identifier"]
    detail = context.test.client.get(f"/api/articles/id/{first_id}/")
    assert detail.status_code == 200
    assert detail.json()["article"]["content"]


@then('el sistema presenta el artículo "{url}" sin alterar sus caracteres')
def step_assert_utf8_preserved(context, url):
    assert context.response.status_code == 200
    assert context.response.json()["article"]["url"] == url


@then("el sistema presenta el formulario de edición del artículo")
def step_assert_edit_form_presented(context):
    assert context.response.status_code == 200
    payload = context.response.json()
    assert "article_types" in payload
    assert "fields" in payload


@then('el sistema registra el artículo "{url}" con un identificador único')
def step_assert_article_registered_with_uuid(context, url):
    assert context.response.status_code == 201
    payload = context.response.json()
    assert payload["url"] == url
    assert uuid.UUID(payload["identifier"])
    assert ArticleRepository().get_by_id(payload["identifier"]) is not None


@then("el sistema informa los campos con error")
def step_assert_field_errors(context):
    assert context.response.status_code == 400
    assert "url" in context.response.json()["field_errors"]


@then("no registra el artículo")
@then("el sistema no registra el artículo")
def step_assert_no_article_registered(context):
    assert Article.objects.count() == context.before_count


@then("solicita iniciar sesión nuevamente")
def step_assert_requires_relogin(context):
    assert context.response.status_code == 401


@then('el artículo "{url}" conserva exactamente el contenido "{expected}"')
def step_assert_exact_content_preserved(context, url, expected):
    assert context.response.status_code == 201
    public_resp = context.test.client.get(f"/api/articles/{url}/")
    assert public_resp.status_code == 200
    assert public_resp.json()["article"]["content"] == expected


@then("el sistema guarda los cambios")
def step_assert_changes_saved(context):
    assert context.response.status_code == 200
    assert context.response.json()["content"] == context.updated_content


@then('el sitio público presenta el contenido actualizado de "{url}"')
def step_assert_public_shows_updated(context, url):
    public_resp = context.test.client.get(f"/api/articles/{url}/")
    assert public_resp.status_code == 200
    assert public_resp.json()["article"]["content"] == context.updated_content


@then("el sistema informa que el artículo fue eliminado")
def step_assert_article_was_deleted(context):
    assert context.response.status_code == 404
    assert "eliminado" in context.response.json()["detail"].lower()


@then("no guarda los cambios")
def step_assert_changes_not_saved(context):
    assert ArticleRepository().get_by_id(context.article.identifier) is None


@then("el sistema presenta los cambios más recientes antes de guardar")
def step_assert_latest_changes_presented(context):
    assert context.response.status_code == 409
    latest = context.response.json()["latest_article"]
    assert latest["content"] == context.concurrent_content


@then("no sobrescribe los cambios del otro editor sin confirmación")
def step_assert_no_silent_overwrite(context):
    persisted = ArticleRepository().get_by_id(context.article.identifier)
    assert persisted.content == context.concurrent_content


@then('el artículo "{url}" se borra definitivamente')
def step_assert_permanently_deleted(context, url):
    assert context.response.status_code == 200
    assert ArticleRepository().get_by_id(context.article.identifier) is None


@then("deja de estar disponible en el sitio público")
def step_assert_not_in_public_site(context):
    resp = context.test.client.get(f"/api/articles/{context.article.url}/")
    assert resp.status_code == 404


@then("el sistema rechaza la eliminación sin confirmación")
def step_assert_delete_rejected_without_confirmation(context):
    assert context.response.status_code == 400


@then('el artículo "{url}" sigue disponible en el sitio público')
def step_assert_still_in_public_site(context, url):
    resp = context.test.client.get(f"/api/articles/{url}/")
    assert resp.status_code == 200
