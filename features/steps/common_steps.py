"""Pasos BDD compartidos entre escenarios del proyecto."""

from behave import given, then

from dictionary.repositories import ArticleTypeRepository
from registration.models import UserRole
from registration.repositories import UserRepository


@given('que el editor "{email}" tiene una sesión activa')
def step_editor_has_active_session(context, email):
    ArticleTypeRepository().get_or_create("Entrada")
    user_repo = UserRepository()
    editor = user_repo.get_by_identifier(email)
    if editor is None:
        editor = user_repo.create_user_with_role(
            username=email,
            email=email,
            password="EditorPassword#2026",
            role=UserRole.EDITOR,
        )
    context.editor = editor
    context.editor_email = email
    context.test.client.force_login(editor)


@then('el sistema informa "{message}"')
def step_assert_system_informs(context, message):
    assert context.response.status_code in (200, 400, 401, 404, 409)
    payload = context.response.json()
    actual = payload.get("detail") or payload.get("message") or ""
    assert actual.rstrip(".") == message.rstrip(".")
