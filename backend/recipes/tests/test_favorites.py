from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from pantry.models import PantryItem, Product
from recipes.models import Favorite, Recipe, RecipeIngredient


class FavoriteTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("favorite-user", "fav@example.com")
        self.other = get_user_model().objects.create_user("other-favorite", "otherfav@example.com")
        self.recipe = Recipe.objects.create(
            title="Omlet", description="Prosty omlet", category="breakfast",
            total_time_minutes=10, servings=1,
            instructions=[{"step": 1, "text": "Usmaż jajka."}], content_hash="c" * 64,
        )
        self.product = Product.objects.create(name="Jajko", default_unit="pcs")
        RecipeIngredient.objects.create(
            recipe=self.recipe, product=self.product, name="Jajko", quantity=2, unit="pcs",
        )
        self.url = reverse("recipes:favorite-change", args=[self.recipe.pk])
        self.list_url = reverse("recipes:favorites")
        self.client.force_login(self.user)

    def test_save_is_idempotent_and_list_shows_current_stock(self):
        for _ in range(2):
            self.assertRedirects(self.client.post(self.url), self.list_url)
        self.assertEqual(Favorite.objects.filter(user=self.user).count(), 1)
        self.assertContains(self.client.get(self.list_url), "Jajko — 2")
        PantryItem.objects.create(user=self.user, product=self.product, quantity=2, unit="pcs")
        self.assertContains(self.client.get(self.list_url), "Masz wszystkie wymagane składniki")
        self.assertContains(self.client.get(self.list_url), "Usuń z ulubionych")

    def test_remove_preserves_other_users_favorite_and_recipe(self):
        Favorite.objects.create(user=self.user, recipe=self.recipe)
        Favorite.objects.create(user=self.other, recipe=self.recipe)
        self.client.post(self.url, {"operation": "remove"})
        self.assertFalse(Favorite.objects.filter(user=self.user).exists())
        self.assertTrue(Favorite.objects.filter(user=self.other).exists())
        self.assertTrue(Recipe.objects.filter(pk=self.recipe.pk).exists())
        self.assertNotContains(self.client.get(self.list_url), "Omlet")

    def test_post_required_and_csrf_protected_and_redirect_is_safe(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        self.assertEqual(client.post(self.url).status_code, 403)
        response = self.client.post(self.url, {"next": "https://example.com/"})
        self.assertRedirects(response, self.list_url)
        self.client.logout()
        self.assertRedirects(self.client.get(self.list_url), f"{reverse('users:login')}?next={self.list_url}")

    def test_api_add_remove_and_account_isolation(self):
        client = APIClient()
        client.force_authenticate(self.user)
        url = reverse("recipe-favorite", args=[self.recipe.pk])
        self.assertEqual(client.post(url).status_code, 201)
        client.force_authenticate(self.other)
        self.assertEqual(client.delete(url).status_code, 204)
        self.assertTrue(Favorite.objects.filter(user=self.user).exists())
        client.force_authenticate(self.user)
        self.assertEqual(client.delete(url).status_code, 204)
        self.assertEqual(client.delete(url).status_code, 204)
        self.assertFalse(Favorite.objects.exists())
