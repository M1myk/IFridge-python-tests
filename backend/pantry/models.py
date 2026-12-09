from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.db.models.functions import Lower, Trim


class Product(models.Model):
    class Unit(models.TextChoices):
        GRAM = "g", "Gramy"
        MILLILITER = "ml", "Mililitry"
        PIECE = "pcs", "Sztuki"

    name = models.CharField(max_length=120)
    default_unit = models.CharField(max_length=3, choices=Unit.choices)
    is_pantry_staple = models.BooleanField(default=False)
    aliases = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "pantry_product"
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                Lower(Trim("name")), name="uq_product_name_normalized"
            ),
        ]

    def clean(self):
        super().clean()
        self.name = " ".join(self.name.split())
        if not self.name:
            raise ValidationError({"name": "Nazwa produktu nie może być pusta."})
        if not isinstance(self.aliases, list) or not all(
            isinstance(alias, str) for alias in self.aliases
        ):
            raise ValidationError({"aliases": "Synonimy muszą być listą napisów."})

    def save(self, *args, **kwargs):
        self.name = " ".join(self.name.split())
        self.full_clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class PantryItem(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="pantry_items"
    )
    product = models.ForeignKey(
        Product, on_delete=models.PROTECT, related_name="pantry_items"
    )
    quantity = models.DecimalField(max_digits=10, decimal_places=3)
    unit = models.CharField(max_length=3, choices=Product.Unit.choices)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "pantry_pantryitem"
        ordering = ["product__name"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "product"], name="uq_pantry_user_product"
            ),
            models.CheckConstraint(
                condition=Q(quantity__gt=0), name="ck_pantry_quantity_positive"
            ),
        ]

    def clean(self):
        super().clean()
        if self.product_id and self.unit != self.product.default_unit:
            raise ValidationError({
                "unit": "Jednostka musi odpowiadać jednostce produktu."
            })

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.user}: {self.product} ({self.quantity} {self.unit})"
