from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from pantry.models import PantryItem, Product


class ProductCreationTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("ola", "ola@example.com")
        self.client.force_login(self.user)

    def test_catalog_form_creates_shared_product_without_stock(self):
        response = self.client.post(reverse("pantry:product-add"), {
            "name": "  Mąka   żytnia  ", "default_unit": "g", "is_pantry_staple": True,
        })
        self.assertRedirects(response, reverse("pantry:product-list"))
        product = Product.objects.get(name="Mąka żytnia")
        self.assertFalse(product.is_pantry_staple)
        self.assertFalse(PantryItem.objects.exists())
        self.client.logout()
        self.assertContains(self.client.get(reverse("pantry:product-list")), "Mąka żytnia")

    def test_pantry_form_creates_shared_product_and_own_stock(self):
        response = self.client.post(reverse("pantry:item-add-new"), {
            "name": "Mleko", "default_unit": "ml", "quantity": "250.125",
        })
        self.assertRedirects(response, reverse("pantry:item-list"))
        product = Product.objects.get(name="Mleko")
        item = PantryItem.objects.get(product=product, user=self.user)
        self.assertEqual((item.quantity, item.unit), (Decimal("250.125"), "ml"))

    def test_duplicate_and_invalid_amount_do_not_create_records(self):
        Product.objects.create(name="Mąka żytnia", default_unit="g")
        url = reverse("pantry:item-add-new")
        for name, quantity, field in [
            ("  MĄKA   ŻYTNIA ", "2", "name"),
            ("Mleko", "0", "quantity"),
        ]:
            with self.subTest(field=field):
                response = self.client.post(url, {
                    "name": name, "default_unit": "g", "quantity": quantity,
                })
                self.assertIn(field, response.context["form"].errors)
        self.assertEqual(Product.objects.count(), 1)
        self.assertFalse(PantryItem.objects.exists())

    def test_product_is_rolled_back_if_stock_save_fails(self):
        with patch("pantry.views.add_item", side_effect=ValidationError("Błąd zapisu zapasu.")):
            response = self.client.post(reverse("pantry:item-add-new"), {
                "name": "Mleko", "default_unit": "ml", "quantity": "100",
            })
        self.assertContains(response, "Błąd zapisu zapasu.")
        self.assertFalse(Product.objects.exists())
        self.assertFalse(PantryItem.objects.exists())

    def test_creation_requires_login(self):
        self.client.logout()
        for name in ("pantry:product-add", "pantry:item-add-new"):
            url = reverse(name)
            response = self.client.post(url, {"name": "Mleko", "default_unit": "ml", "quantity": 1})
            self.assertRedirects(response, f"{reverse('users:login')}?next={url}")
        self.assertFalse(Product.objects.exists())
