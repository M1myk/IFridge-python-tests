from decimal import Decimal

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase

from pantry.models import Product
from recipes.models import (
    Favorite, Recipe, RecipeIngredient, RecipeSearch, SearchResult,
)


class RecipeModelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user(
            "ola", "ola@example.com", "secure-Password12"
        )
        cls.product = Product.objects.create(
            name="Sól", default_unit="g", is_pantry_staple=True
        )
        cls.recipe = Recipe.objects.create(
            title="Omlet", description="Prosty omlet",
            category=Recipe.Category.BREAKFAST, total_time_minutes=10,
            servings=1, instructions=[{"step": 1, "text": "Usmaż."}],
            content_hash="a" * 64,
        )
        cls.search = RecipeSearch.objects.create(
            user=cls.user, fingerprint="b" * 64,
            filters={"category": "breakfast", "time_filter": "short"},
            pantry_snapshot=[], prompt_version="recipe_prompt_v1",
            schema_version="recipe_schema_v1",
        )

    def test_required_ingredient_without_quantity_rejected(self):
        ingredient = RecipeIngredient(
            recipe=self.recipe, name="Sól", product=self.product,
            unit="g", is_optional=False, quantity=None,
        )
        with self.assertRaises(ValidationError):
            ingredient.save()

    def test_staple_flag_comes_from_catalog(self):
        ingredient = RecipeIngredient.objects.create(
            recipe=self.recipe, name="Sól", product=self.product,
            unit="g", quantity=Decimal("2"), is_optional=False,
            is_pantry_staple=False,
        )
        self.assertTrue(ingredient.is_pantry_staple)

    def test_results_rank_limited_to_five(self):
        result = SearchResult(
            search=self.search, recipe=self.recipe,
            rank=6, missing_ingredients=[], match_status="available",
        )
        with self.assertRaises(ValidationError):
            result.full_clean()

    def test_favorite_unique_per_user_recipe(self):
        Favorite.objects.create(user=self.user, recipe=self.recipe)
        with self.assertRaises(ValidationError):
            Favorite(user=self.user, recipe=self.recipe).full_clean()

    def test_all_models_registered_in_admin(self):
        for model in (Recipe, RecipeIngredient, Favorite, RecipeSearch, SearchResult):
            self.assertIn(model, admin.site._registry)
