from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Własny model użytkownika — musi powstać przed pierwszą migracją."""

    email = models.EmailField(unique=True)

    REQUIRED_FIELDS = ["email"]

    def __str__(self):
        return self.username
