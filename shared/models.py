import uuid

from django.db import models

# Create your models here.


class BaseUniqueModel(models.Model):
    identifier = models.UUIDField(
        primary_key=True, default=uuid.uuid4, editable=False, unique=True
    )

    class Meta:
        abstract = True
