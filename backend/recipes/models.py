from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator, RegexValidator
from django.db import models
from django.db.models import Q

from pantry.models import Product


SHA256_VALIDATOR = RegexValidator(
    regex=r"^[0-9a-f]{64}$",
    message="Wymagany 64-znakowy hash SHA-256 (małe litery, hex).",
)


class Tag(models.Model):
    name = models.CharField(max_length=60, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Recipe(models.Model):
    class Category(models.TextChoices):
        DESSERT = "dessert", "Deser"
        SOUP = "soup", "Zupa"
        MAIN = "main", "Danie główne"
        BREAKFAST = "breakfast", "Śniadanie"
        SALAD = "salad", "Sałatka"
        SNACK = "snack", "Przekąska"
        OTHER = "other", "Inne"

    tags = models.ManyToManyField(Tag, blank=True, related_name="recipes")
    title = models.CharField(max_length=200)
    description = models.TextField()
    category = models.CharField(max_length=20, choices=Category.choices)
    total_time_minutes = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    servings = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    instructions = models.JSONField(default=list)
    content_hash = models.CharField(
        max_length=64, unique=True, validators=[SHA256_VALIDATOR]
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "recipes_recipe"
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(total_time_minutes__gt=0), name="ck_recipe_time_positive"
            ),
            models.CheckConstraint(
                condition=Q(servings__gt=0), name="ck_recipe_servings_positive"
            ),
        ]

    def __str__(self):
        return self.title


class RecipeIngredient(models.Model):
    recipe = models.ForeignKey(
        Recipe, on_delete=models.CASCADE, related_name="ingredients"
    )
    product = models.ForeignKey(
        Product, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="recipe_ingredients",
    )
    name = models.CharField(max_length=120)
    quantity = models.DecimalField(
        max_digits=10, decimal_places=3, null=True, blank=True
    )
    unit = models.CharField(max_length=3, choices=Product.Unit.choices)
    is_optional = models.BooleanField(default=False)
    is_pantry_staple = models.BooleanField(default=False)

    class Meta:
        db_table = "recipes_recipeingredient"
        constraints = [
            models.CheckConstraint(
                condition=Q(quantity__gt=0) | Q(quantity__isnull=True),
                name="ck_ingredient_quantity_positive_or_null",
            ),
        ]

    def clean(self):
        super().clean()
        if not self.is_optional and self.quantity is None:
            raise ValidationError({
                "quantity": "Wymagany składnik musi mieć określoną ilość."
            })
        if self.product_id and self.unit != self.product.default_unit:
            raise ValidationError({
                "unit": "Jednostka składnika musi odpowiadać jednostce produktu."
            })

    def save(self, *args, **kwargs):
        # Flaga jest zarządzana przez katalog Product, nie przez odpowiedź AI.
        self.is_pantry_staple = bool(
            self.product_id and self.product.is_pantry_staple
        )
        self.full_clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} — {self.recipe.title}"


class Favorite(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="favorites"
    )
    recipe = models.ForeignKey(
        Recipe, on_delete=models.CASCADE, related_name="favorites"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "recipes_favorite"
        constraints = [
            models.UniqueConstraint(
                fields=["user", "recipe"], name="uq_favorite_user_recipe"
            ),
        ]

    def __str__(self):
        return f"{self.user} — {self.recipe}"


class RecipeSearch(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name="recipe_searches",
    )
    fingerprint = models.CharField(max_length=64, validators=[SHA256_VALIDATOR])
    filters = models.JSONField(default=dict)
    pantry_snapshot = models.JSONField(default=list)
    prompt_version = models.CharField(max_length=64)
    schema_version = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "recipes_recipesearch"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "fingerprint"], name="uq_search_user_fingerprint"
            ),
        ]

    def __str__(self):
        return f"Wyszukiwanie #{self.pk} — {self.user}"


class SearchResult(models.Model):
    class MatchStatus(models.TextChoices):
        AVAILABLE = "available", "Dostępny"
        MISSING = "missing", "Braki składników"

    search = models.ForeignKey(
        RecipeSearch, on_delete=models.CASCADE, related_name="results"
    )
    recipe = models.ForeignKey(
        Recipe, on_delete=models.PROTECT, related_name="search_results"
    )
    rank = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    missing_ingredients = models.JSONField(default=list)
    match_status = models.CharField(
        max_length=10, choices=MatchStatus.choices
    )

    class Meta:
        db_table = "recipes_searchresult"
        ordering = ["rank"]
        constraints = [
            models.UniqueConstraint(
                fields=["search", "rank"], name="uq_result_search_rank"
            ),
            models.UniqueConstraint(
                fields=["search", "recipe"], name="uq_result_search_recipe"
            ),
            models.CheckConstraint(
                condition=Q(rank__gte=1) & Q(rank__lte=5),
                name="ck_result_rank_1_to_5",
            ),
        ]

    def __str__(self):
        return f"#{self.rank}: {self.recipe.title}"
