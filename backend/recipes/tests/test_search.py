from decimal import Decimal
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from pantry.models import PantryItem, Product
from recipes.models import Recipe, RecipeIngredient


class RecipeSearchTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.user = users.create_user("jan", "jan@example.com")
        cls.other_user = users.create_user("ola", "ola@example.com")
        call_command("seed_recipes", stdout=StringIO())

    def setUp(self):
        self.url = reverse("recipes:search")
        self.client.force_login(self.user)

    def test_filters_and_missing_quantities_from_current_users_stock(self):
        milk = Product.objects.get(name="Mleko")
        PantryItem.objects.create(user=self.user, product=milk, quantity=50, unit="ml")
        PantryItem.objects.create(user=self.other_user, product=milk, quantity=500, unit="ml")

        response = self.client.get(self.url, {"category": "soup", "time_filter": "medium"})

        self.assertContains(response, "Krem z marchewki")
        self.assertContains(response, "Mleko — 50 ml")
        self.assertNotContains(response, "Jajecznica na maśle")
        self.assertNotContains(response, "Zapiekanka ziemniaczana")
        self.assertEqual(
            {item.name for item in response.context["matches"][0].missing},
            {"Mleko", "Marchew", "Ziemniak"},
        )

    def test_repeated_ingredients_share_stock_and_optional_items_are_ignored(self):
        recipe = Recipe.objects.get(title="Jajecznica na maśle")
        egg = Product.objects.get(name="Jajko")
        butter = Product.objects.get(name="Masło")
        RecipeIngredient.objects.create(
            recipe=recipe, product=egg, name="Jajko", quantity=1, unit="pcs",
        )
        RecipeIngredient.objects.create(
            recipe=recipe, name="Pieprz", quantity=1, unit="g", is_optional=True,
        )
        stock = PantryItem.objects.create(user=self.user, product=egg, quantity=2, unit="pcs")
        PantryItem.objects.create(user=self.user, product=butter, quantity=10, unit="g")

        response = self.client.get(self.url, {"time_filter": "short"})
        missing = response.context["matches"][0].missing
        self.assertEqual([(item.name, item.quantity) for item in missing], [("Jajko", Decimal(1))])

        stock.quantity = 3
        stock.save()
        self.assertContains(
            self.client.get(self.url, {"time_filter": "short"}),
            "Masz wszystkie wymagane składniki",
        )

    def test_invalid_filter_is_shown_and_anonymous_visitor_must_log_in(self):
        response = self.client.get(self.url, {"time_filter": "invalid"})
        self.assertIn("time_filter", response.context["form"].errors)
        self.assertNotContains(response, "Propozycje przepisów")

        self.client.logout()
        self.assertRedirects(self.client.get(self.url), f"{reverse('users:login')}?next={self.url}")

    def test_initial_page_does_not_recommend_saved_recipes(self):
        response = self.client.get(self.url)
        self.assertNotContains(response, "Jajecznica na maśle")
        self.assertNotContains(response, "Brak przepisów")
        self.assertIsNone(response.context["matches"])
        self.assertContains(response, "Szukaj przepisów")
        self.assertContains(response, "Wygeneruj")

    def test_running_seed_twice_preserves_existing_recipes_and_ingredients(self):
        counts = (Recipe.objects.count(), RecipeIngredient.objects.count())
        call_command("seed_recipes", stdout=StringIO())
        self.assertEqual((Recipe.objects.count(), RecipeIngredient.objects.count()), counts)
