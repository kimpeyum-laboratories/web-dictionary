"""Pasos BDD (glue code) para el caso de uso CU-02: Buscar artículos."""

from urllib.parse import urlencode

from behave import given, then, when

from dictionary.repositories import ArticleRepository, ArticleTypeRepository


@given('que existen los artículos "{first}", "{second}" y "{third}"')
def step_create_three_articles(context, first, second, third):
    art_type, _ = ArticleTypeRepository().get_or_create("Entrada")
    repo = ArticleRepository()
    for url in (first, second, third):
        repo.create_article(
            url=url,
            content=f"Entrada lingüística de {url}",
            article_type=art_type,
        )


@when('el usuario busca "{pattern}"')
def step_user_searches(context, pattern):
    query_string = urlencode({"q": pattern})
    context.response = context.test.client.get(f"/api/search/?{query_string}")


@then('el sistema presenta un listado con "{first}", "{second}" y "{third}"')
def step_assert_search_list_matches(context, first, second, third):
    assert context.response.status_code == 200
    urls = {item["url"] for item in context.response.json()["articles"]}
    assert {first, second, third}.issubset(urls)


@then("el listado contiene {count:d} artículos")
def step_assert_search_count(context, count):
    assert context.response.status_code == 200
    assert context.response.json()["count"] == count


@then('el listado contiene el artículo "{url}"')
def step_assert_search_contains_article(context, url):
    assert context.response.status_code == 200
    urls = [item["url"] for item in context.response.json()["articles"]]
    assert url in urls
