"""Configuración del entorno de pruebas BDD para behave-django."""

import tempfile
from pathlib import Path

from django.test import override_settings


def before_scenario(context, _scenario):
    """Aísla el almacén de páginas publicadas CT-06 por escenario."""
    context.tmp_pages_dir = tempfile.TemporaryDirectory()
    context.pages_override = override_settings(
        PUBLISHED_PAGES_DIR=Path(context.tmp_pages_dir.name)
    )
    context.pages_override.enable()


def after_scenario(context, _scenario):
    """Limpia la configuración temporal de páginas publicadas."""
    override = getattr(context, "pages_override", None)
    if override is not None:
        override.disable()
    tmp_dir = getattr(context, "tmp_pages_dir", None)
    if tmp_dir is not None:
        tmp_dir.cleanup()
