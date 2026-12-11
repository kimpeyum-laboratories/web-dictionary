from django.db import models
from shared.models import BaseUniqueModel

# Create your models here.


class Source(BaseUniqueModel):
    language = models.CharField(db_index=True, max_length=24)


class Entry(BaseUniqueModel):
    language = models.CharField(db_index=True, max_length=24)
    url = models.SlugField(
        allow_unicode=True, blank=True, max_length=255, null=False
    )


class EntryWrittenForm(BaseUniqueModel):
    entry = models.ForeignKey(
        Entry,
        on_delete=models.CASCADE,
        related_name="written_as",
    )
    written_form = models.CharField(db_index=True, max_length=255)
    phonetic_form = models.CharField(blank=True, max_length=255)


# class EntryAudioForm(BaseUniqueModel):
#     entry = models.ForeignKey(
#         Entry,
#         on_delete=models.CASCADE,
#         related_name="pronounced_as",
#     )
#     source = models.ForeignKey(
#         Source,
#         on_delete=models.PROTECT,
#         related_name="resources",
#     )
#     phonetic_form = models.CharField(blank=True, max_length=255)


class Article(BaseUniqueModel):
    complex_form_of = models.ForeignKey(
        "self",
        blank=True,
        null=True,
        on_delete=models.CASCADE,
        related_name="complex_forms",
    )
    entry = models.ForeignKey(
        Entry,
        null=True,
        on_delete=models.SET_NULL,
        related_name="articled_where_title",
    )
    etymology = models.TextField(blank=True)
    source = models.ForeignKey(
        Source,
        on_delete=models.PROTECT,
        related_name="articles",
    )
    subentries = models.ManyToManyField(
        Entry,
        blank=True,
        related_name="articles_where_subtitle",
    )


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


class ExampleWrittenForm(BaseUniqueModel):
    example = models.ForeignKey(
        Example,
        on_delete=models.CASCADE,
        related_name="written_as",
    )


# class ExampleAudioForm(BaseUniqueModel):
#     example = models.ForeignKey(
#         Example,
#         on_delete=models.CASCADE,
#         related_name="pronounced_as",
#     )
