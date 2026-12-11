from django.db import models

from dictionary.constants import ArticlePrivacyLevel
from shared.models import BaseUniqueModel

# Create your models here.


class Language(BaseUniqueModel):
    code = models.CharField(max_length=64, unique=True)
    glottonym = models.CharField(max_length=255)

    def __str__(self) -> str:
        return self.glottonym


class Script(BaseUniqueModel):
    language = models.ForeignKey(
        Language,
        on_delete=models.CASCADE,
        related_name="scripts",
    )
    code = models.CharField(max_length=64, unique=True)

    def __str__(self) -> str:
        return self.code


class Entry(BaseUniqueModel):
    language = models.ForeignKey(
        Language,
        on_delete=models.CASCADE,
        related_name="entries",
    )

    def __str__(self) -> str:
        return str(self.identifier)


class EntryPhoneticForm(BaseUniqueModel):
    entry = models.ForeignKey(
        Entry,
        on_delete=models.CASCADE,
        related_name="pronounced_as",
    )
    phonetic_form = models.CharField(db_index=True, max_length=255)

    def __str__(self) -> str:
        return self.phonetic_form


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

    def __str__(self) -> str:
        return self.written_form


class ArticleType(BaseUniqueModel):
    name = models.CharField(max_length=100, unique=True)
    required_fields = models.JSONField(default=list, blank=True)

    def __str__(self) -> str:
        return self.name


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
    url = models.CharField(max_length=255, db_index=True, default="")
    article_type = models.ForeignKey(
        ArticleType,
        on_delete=models.PROTECT,
        related_name="articles",
        null=True,
        blank=True,
    )
    content = models.TextField(blank=True)
    normalized_search_text = models.TextField(blank=True, db_index=True)
    privacy_level = models.IntegerField(
        choices=[(lvl.value, lvl.name) for lvl in ArticlePrivacyLevel],
        default=ArticlePrivacyLevel.PUBLIC,
    )
    version = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return self.url or str(self.identifier)


class Sense(BaseUniqueModel):
    article = models.ForeignKey(
        Article,
        on_delete=models.CASCADE,
        related_name="senses",
    )
    definition = models.TextField(blank=True)
    note = models.TextField(blank=True)

    def __str__(self) -> str:
        return self.definition[:50]


class Example(BaseUniqueModel):
    sense = models.ForeignKey(
        Sense,
        on_delete=models.CASCADE,
        related_name="examples",
    )
    note = models.TextField(blank=True)
    translations = models.JSONField(blank=True, default=dict)

    def __str__(self) -> str:
        return str(self.identifier)
