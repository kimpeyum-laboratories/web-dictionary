"""Rutas autenticadas para administración de artículos (CT-02)."""

from django.urls import path

from .views import (
    api_article_detail,
    api_article_form,
    api_articles_collection,
)

urlpatterns = [
    path(
        "api/manage/articles/form/",
        api_article_form,
        name="api_article_form",
    ),
    path(
        "api/manage/articles/",
        api_articles_collection,
        name="api_articles_collection",
    ),
    path(
        "api/manage/articles/<uuid:article_id>/",
        api_article_detail,
        name="api_article_detail",
    ),
]
