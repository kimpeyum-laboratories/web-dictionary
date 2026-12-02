import uuid

from django.db import models
from shared.models import BaseUniqueModel

# Create your models here.


class Source(BaseUniqueModel):
    pass


class Entry(BaseUniqueModel):
    pass


class EntryWrittenForm(BaseUniqueModel):
    entry = models.ForeignKey(
        Entry,
        on_delete=models.CASCADE,
        related_name="written_as",
    )


class Resource(BaseUniqueModel):
    # Represents a static resource.
    source = models.ForeignKey(
        Source,
        null=True,
        on_delete=models.SET_NULL,
        related_name="resources",
    )

    class Meta:
        abstract = True


class EntryAudioForm(Resource):
    entry = models.ForeignKey(
        Entry,
        on_delete=models.CASCADE,
        related_name="pronounced_as",
    )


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
        related_name="articled_where_entry",
    )
    source = models.ForeignKey(
        Source,
        null=True,
        on_delete=models.SET_NULL,
        related_name="articles",
    )
    subentries = models.ManyToManyField(
        Entry,
        blank=True,
        related_name="articles_where_subentry",
    )


class Sense(BaseUniqueModel):
    article = models.ForeignKey(
        Article,
        on_delete=models.CASCADE,
        related_name="senses",
    )


class Example(BaseUniqueModel):
    sense = models.ForeignKey(
        Sense,
        on_delete=models.CASCADE,
        related_name="examples",
    )


class ExampleWrittenForm(BaseUniqueModel):
    example = models.ForeignKey(
        Example,
        on_delete=models.CASCADE,
        related_name="written_as",
    )


class ExampleAudioForm(Resource):
    example = models.ForeignKey(
        Example,
        on_delete=models.CASCADE,
        related_name="pronounced_as",
    )
