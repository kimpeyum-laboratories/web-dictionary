"""Pasos BDD (glue code) para el caso de uso CU-05: Iniciar sesión."""

import json

from behave import given, then, when

from registration.models import UserRole
from registration.repositories import UserRepository
from registration.services import AuthenticationService
from shared.exceptions import AccountLockedError, AuthenticationError


@given('que existe la cuenta de editor "{email}" con contraseña "{password}"')
def step_create_editor_account(context, email, password):
    repo = UserRepository()
    context.editor_email = email
    context.editor_password = password
    context.editor_user = repo.create_user_with_role(
        username=email,
        email=email,
        password=password,
        role=UserRole.EDITOR,
    )


@given('que la cuenta "{email}" conserva la contraseña asignada por defecto')
def step_mark_default_password(context, email):
    user = UserRepository().get_by_identifier(email)
    profile = user.profile
    profile.must_change_password = True
    profile.save(update_fields=["must_change_password"])


@given("que el usuario acumula {attempts:d} intentos fallidos consecutivos")
def step_accumulate_failed_attempts(context, attempts):
    service = AuthenticationService()
    for _ in range(attempts):
        try:
            service.authenticate(
                context.editor_email, "contrasena_incorrecta_bdd"
            )
        except (AuthenticationError, AccountLockedError):
            pass


@when('el usuario ingresa "{identifier}" y la contraseña "{password}"')
def step_submit_credentials(context, identifier, password):
    context.response = context.test.client.post(
        "/api/auth/login/",
        data=json.dumps({"identifier": identifier, "password": password}),
        content_type="application/json",
    )


@when("el usuario inicia sesión con esa contraseña")
def step_submit_saved_credentials(context):
    context.response = context.test.client.post(
        "/api/auth/login/",
        data=json.dumps(
            {
                "identifier": context.editor_email,
                "password": context.editor_password,
            }
        ),
        content_type="application/json",
    )


@when("el sistema evalúa el estado de la cuenta")
def step_evaluate_account_status(context):
    context.account_status = AuthenticationService().evaluate_account_status(
        context.editor_email
    )


@then("el sistema inicia la sesión")
def step_assert_session_started(context):
    assert context.response.status_code == 200
    session_resp = context.test.client.get("/api/auth/session/")
    assert session_resp.status_code == 200


@then('presenta las funciones del rol "{expected_role}"')
def step_assert_role_capabilities(context, expected_role):
    payload = context.response.json()
    assert payload["role"] == expected_role
    assert "create_article" in payload["capabilities"]


@then('el sistema informa "{message}"')
def step_assert_error_message(context, message):
    assert context.response.status_code == 401
    assert context.response.json()["detail"] == message


@then("no inicia la sesión")
def step_assert_no_session(context):
    session_resp = context.test.client.get("/api/auth/session/")
    assert session_resp.status_code == 401


@then("el sistema exige definir una contraseña propia")
def step_assert_password_change_required(context):
    assert context.response.status_code == 403
    assert context.response.json()["password_change_required"] is True


@then('la cuenta queda "{expected_status}"')
def step_assert_account_status(context, expected_status):
    assert context.account_status == expected_status
