from django.db import models
from shared.models import BaseUniqueModel

# Create your models here.


class Language(BaseUniqueModel):
    code = models.CharField(max_length=64, unique=True)
    glottonym = models.CharField(max_length=255)


class Script(BaseUniqueModel):
    language = models.ForeignKey(
        Language,
        on_delete=models.CASCADE,
        related_name="scripts",
    )
    code = models.CharField(max_length=64, unique=True)


class Entry(BaseUniqueModel):
    language = models.ForeignKey(
        Language,
        on_delete=models.CASCADE,
        related_name="entries",
    )


class EntryPhoneticForm(BaseUniqueModel):
    entry = models.ForeignKey(
        Entry,
        on_delete=models.CASCADE,
        related_name="pronounced_as",
    )
    phonetic_form = models.CharField(db_index=True, max_length=255)


class EntryWrittenForm(BaseUniqueModel):
    entry = models.ForeignKey(
        Entry,
        on_delete=models.CASCADE,
        related_name="written_as",
    )
    script = models.ForeignKey(
        Script,
        on_delete=models.CASCADE,
        related_name="written_forms",
    )
    written_form = models.CharField(db_index=True, max_length=255)


class Article(BaseUniqueModel):
    entry = models.ForeignKey(
        Entry,
        on_delete=models.PROTECT,
        related_name="articles_where_title",
    )
    main_article = models.ForeignKey(
        "self",
        blank=True,
        null=True,
        on_delete=models.CASCADE,
        related_name="complex_forms",
    )
    subentries = models.ManyToManyField(
        Entry,
        blank=True,
        related_name="articles_where_subtitle",
    )
    etymology = models.TextField(blank=True)


class Sense(BaseUniqueModel):
    article = models.ForeignKey(
        Article,
        on_delete=models.CASCADE,
        related_name="senses",
    )
    definition = models.TextField(blank=True)
    note = models.TextField(blank=True)


class Example(BaseUniqueModel):
    sense = models.ForeignKey(
        Sense,
        on_delete=models.CASCADE,
        related_name="examples",
    )
    note = models.TextField(blank=True)
    translations = models.JSONField(blank=True, default=dict)
