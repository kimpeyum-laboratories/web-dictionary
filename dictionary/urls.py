"""Rutas públicas del sitio de consulta (CT-01)."""

from django.urls import path

from .views import (
    api_article_by_id,
    api_article_by_url,
    api_search,
    article_by_url,
    entry,
    index,
    search,
)

urlpatterns = [
    path("", index, name="index"),
    path("entry/<uuid:id>/", entry, name="entry"),
    path("articles/<str:url>/", article_by_url, name="article_by_url"),
    path("search/", search, name="search"),
    path("api/search/", api_search, name="api_search"),
    path(
        "api/articles/id/<uuid:article_id>/",
        api_article_by_id,
        name="api_article_by_id",
    ),
    path(
        "api/articles/<str:url>/",
        api_article_by_url,
        name="api_article_by_url",
    ),
]
