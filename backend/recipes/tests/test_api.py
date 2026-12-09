from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APITestCase

from pantry.models import Product

from recipes.models import Recipe, Tag


class RecipeAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.staff = users.create_user("staff", "staff@example.com", is_staff=True)
        cls.member = users.create_user("member", "member@example.com")
        cls.product = Product.objects.create(name="Mleko", default_unit="ml")
        cls.tag = Tag.objects.create(name="Szybkie")

    def recipe_data(self):
        return {
            "title": "Koktajl",
            "category": "snack",
            "description": "Koktajl mleczny",
            "servings": 1,
            "total_time_minutes": 5,
            "ingredients": [
                {"name": "Mleko", "product_id": self.product.pk, "unit": "ml", "quantity": "150"}
            ],
            "instructions": [{"step": 1, "text": "Zmiksuj składniki."}],
            "tag_ids": [self.tag.pk],
        }

    def test_recipe_crud_with_nested_ingredients_and_tags(self):
        self.client.force_authenticate(self.staff)
        url = reverse("recipe-list")
        response = self.client.post(url, self.recipe_data(), format="json")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["ingredient_count"], 1)
        self.assertEqual(response.data["optional_ingredient_count"], 0)
        self.assertEqual(response.data["tags"][0]["name"], self.tag.name)
        self.assertEqual(response.data["ingredients"][0]["product"]["id"], self.product.pk)

        detail = reverse("recipe-detail", args=[response.data["id"]])
        self.assertEqual(self.client.get(url).status_code, 200)
        replacement = self.recipe_data()
        replacement["ingredients"][0]["quantity"] = "200"
        self.assertEqual(self.client.put(detail, replacement, format="json").status_code, 200)
        patched = self.client.patch(detail, {"tag_ids": []}, format="json")
        self.assertEqual(patched.status_code, 200, patched.data)
        self.assertEqual(patched.data["tags"], [])
        self.assertEqual(self.client.get(detail).data["ingredients"][0]["quantity"], "200.000")
        self.assertEqual(self.client.delete(detail).status_code, 204)

    def test_invalid_recipe_rules_prevent_writes(self):
        self.client.force_authenticate(self.staff)
        url = reverse("recipe-list")
        cases = [
            ("instructions", [{"step": 2, "text": "Zmiksuj."}]),
            ("instructions", [{"step": 1, "text": "Zmiksuj."}, {"step": 2, "text": "zmiksuj."}]),
            ("tag_ids", [self.tag.pk, self.tag.pk]),
            ("ingredients", [{"name": "Mleko", "unit": "ml", "is_optional": True}]),
            ("ingredients", [{"name": "Mleko", "product_id": self.product.pk, "unit": "g", "quantity": 2}]),
        ]
        for field, invalid in cases:
            with self.subTest(field=field, invalid=invalid):
                response = self.client.post(url, {**self.recipe_data(), field: invalid}, format="json")
                self.assertEqual(response.status_code, 400, response.data)
                self.assertIn(field, response.data)
        self.assertFalse(Recipe.objects.exists())

    def test_pantry_crud_is_scoped_and_catalog_writes_require_staff(self):
        self.client.force_authenticate(self.member)
        self.assertEqual(self.client.post(reverse("tag-list"), {"name": "Test"}).status_code, 403)
        url = reverse("pantry-item-list")
        response = self.client.post(url, {"product_id": self.product.pk, "quantity": "150"}, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["unit"], "ml")
        detail = reverse("pantry-item-detail", args=[response.data["id"]])
        self.assertEqual(self.client.patch(detail, {"quantity": "40"}, format="json").status_code, 200)
        self.client.force_authenticate(self.staff)
        self.assertEqual(self.client.get(url).data, [])
        self.assertEqual(self.client.delete(detail).status_code, 404)
        self.client.force_authenticate(self.member)
        self.assertEqual(self.client.delete(detail).status_code, 204)

    def test_router_uses_lightweight_recipe_list_and_full_detail(self):
        self.client.force_authenticate(self.staff)
        created = self.client.post(reverse("recipe-list"), self.recipe_data(), format="json")
        self.assertEqual(created.status_code, 201, created.data)
        response = self.client.get(reverse("api-root"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("recipes", response.data)

        result = self.client.get(reverse("recipe-list")).data[0]
        self.assertEqual(result["title"], "Koktajl")
        self.assertNotIn("ingredients", result)
        self.assertNotIn("instructions", result)
        detail = self.client.get(reverse("recipe-detail", args=[result["id"]])).data
        self.assertEqual(detail["ingredients"][0]["name"], "Mleko")

    def test_favorite_actions_and_summary_are_scoped_to_the_current_user(self):
        self.client.force_authenticate(self.staff)
        created = self.client.post(reverse("recipe-list"), self.recipe_data(), format="json")
        self.assertEqual(created.status_code, 201, created.data)
        favorite_url = reverse("recipe-favorite", args=[created.data["id"]])
        favorites_url = reverse("recipe-favorites")
        summary_url = reverse("api-summary")
        self.client.force_authenticate(self.member)
        self.assertEqual(self.client.get(favorite_url).status_code, 405)
        self.assertEqual(self.client.post(favorite_url).status_code, 201)
        self.assertEqual(self.client.post(favorite_url).status_code, 200)
        self.assertEqual([item["id"] for item in self.client.get(favorites_url).data], [created.data["id"]])
        self.assertEqual(self.client.get(summary_url).data["favorite_recipes"], 1)

        self.client.force_authenticate(self.staff)
        self.assertEqual(self.client.get(favorites_url).data, [])
        self.assertEqual(self.client.get(summary_url).data["favorite_recipes"], 0)
        self.client.force_authenticate(user=None)
        self.assertIn(self.client.get(summary_url).status_code, {401, 403})
