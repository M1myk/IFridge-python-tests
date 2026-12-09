from copy import deepcopy
from datetime import timedelta
import json
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from ai_integration.services import GenerationError, generate_recipes
from pantry.models import PantryItem, Product
from recipes.models import Recipe, RecipeSearch
from recipes.search_history import search_recipes


class SearchHistoryTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("history", "history@example.com")
        self.other = get_user_model().objects.create_user("other", "other@example.com")
        product = Product.objects.create(name="Mleko", default_unit="ml")
        self.item = PantryItem.objects.create(user=self.user, product=product, quantity=100, unit="ml")
        self.candidates = [
            {
                "title": f"Przepis {index}", "description": "Mleko", "category": "breakfast",
                "total_time_minutes": 5, "servings": 1,
                "ingredients": [{"name": "Mleko", "quantity": "150", "unit": "ml"}],
                "instructions": [{"step": 1, "text": "Podgrzej mleko."}],
            }
            for index in range(3)
        ]

    def test_cache_stock_invalidation_and_expired_history(self):
        with patch("ai_integration.services.request_candidates", return_value=json.dumps({"recipes": self.candidates})) as api:
            first, matches, cached = search_recipes(user=self.user)
            self.assertFalse(cached)
            self.assertEqual(len(matches), 3)
            self.assertEqual(first.results.count(), 3)
            second, matches, cached = search_recipes(user=self.user)
            self.assertTrue(cached)
            self.assertEqual(first.pk, second.pk)
            api.assert_called_once()
            self.item.quantity = 200
            self.item.save()
            third, _, cached = search_recipes(user=self.user)
            self.assertFalse(cached)
            self.assertNotEqual(first.pk, third.pk)
            third.expires_at = timezone.now() - timedelta(seconds=1)
            third.save()
            fourth, _, cached = search_recipes(user=self.user)
            self.assertNotEqual(third.pk, fourth.pk)
            self.assertEqual(RecipeSearch.objects.count(), 3)

        self.client.force_login(self.user)
        self.assertContains(self.client.get(reverse("recipes:history")), "Przepis 0")
        self.assertContains(self.client.get(reverse("recipes:history-detail", args=[first.pk])), "50 ml")
        self.client.force_login(self.other)
        self.assertNotContains(self.client.get(reverse("recipes:history")), "Przepis 0")
        self.assertEqual(self.client.get(reverse("recipes:history-detail", args=[first.pk])).status_code, 404)

    def test_retry_gets_at_least_three_unique_valid_recipes(self):
        first = {"recipes": self.candidates[:1]}
        second = {"recipes": self.candidates[1:]}
        with patch("ai_integration.services.request_candidates", side_effect=[json.dumps(first), json.dumps(second)]) as api:
            self.assertEqual(len(generate_recipes(user=self.user)), 3)
            self.assertEqual(api.call_count, 2)

    def test_insufficient_results_do_not_save_partial_generation(self):
        with patch("ai_integration.services.request_candidates", return_value=json.dumps({"recipes": self.candidates[:1]})) as api:
            with self.assertRaises(GenerationError):
                search_recipes(user=self.user)
            self.assertEqual(api.call_count, 2)
        self.assertFalse(Recipe.objects.exists())
        self.assertFalse(RecipeSearch.objects.exists())
