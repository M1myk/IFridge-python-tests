from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from pantry.models import PantryItem, Product


class PantryViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user("jan", "jan@example.com", "secret")
        cls.other = get_user_model().objects.create_user("anna", "anna@example.com", "secret")
        cls.product = Product.objects.create(name="Mleko", default_unit="ml")
        cls.other_product = Product.objects.create(name="Jajko", default_unit="pcs")
        cls.foreign_item = PantryItem.objects.create(
            user=cls.other, product=cls.other_product, quantity=2, unit="pcs",
        )

    def setUp(self):
        self.client.force_login(self.user)

    def test_anonymous_users_are_redirected_for_all_pantry_routes(self):
        self.client.logout()
        urls = [reverse("pantry:item-list"), reverse("pantry:item-add")]
        urls += [reverse(f"pantry:item-{action}", args=[self.foreign_item.pk]) for action in ("edit", "delete")]
        for url in urls:
            for method in (self.client.get, self.client.post):
                with self.subTest(url=url, method=method.__name__):
                    response = method(url)
                    self.assertRedirects(response, f"{reverse('users:login')}?next={url}")

    def test_list_only_displays_current_users_items(self):
        response = self.client.get(reverse("pantry:item-list"))
        self.assertContains(response, "Twoja lodówka jest pusta")
        self.assertNotContains(response, "Jajko")
        self.client.post(reverse("pantry:item-add"), {"product": self.product.pk, "quantity": "100"})
        response = self.client.get(reverse("pantry:item-list"))
        self.assertContains(response, "Mleko")
        self.assertNotContains(response, "Jajko")

    def test_add_uses_current_user_and_catalog_unit_and_increments_quantity(self):
        data = {"product": self.product.pk, "quantity": "100.125", "user": self.other.pk, "unit": "g"}
        for _ in range(2):
            self.assertRedirects(self.client.post(reverse("pantry:item-add"), data), reverse("pantry:item-list"))
        item = PantryItem.objects.get(user=self.user, product=self.product)
        self.assertEqual(item.quantity, Decimal("200.250"))
        self.assertEqual(item.unit, "ml")
        self.assertEqual(PantryItem.objects.filter(user=self.user).count(), 1)

    def test_invalid_quantities_and_unknown_product_do_not_create_items(self):
        for quantity in ("0", "-1", "abc", "0.0001", "10000000"):
            with self.subTest(quantity=quantity):
                response = self.client.post(reverse("pantry:item-add"), {"product": self.product.pk, "quantity": quantity})
                self.assertEqual(response.status_code, 200)
                self.assertIn("quantity", response.context["form"].errors)
        response = self.client.post(reverse("pantry:item-add"), {"product": 999999, "quantity": "1"})
        self.assertIn("product", response.context["form"].errors)
        self.assertFalse(PantryItem.objects.filter(user=self.user).exists())

    def test_edit_replaces_quantity_and_cannot_change_product_or_owner(self):
        item = PantryItem.objects.create(user=self.user, product=self.product, quantity=100, unit="ml")
        response = self.client.post(reverse("pantry:item-edit", args=[item.pk]), {
            "quantity": "50.125", "product": self.other_product.pk, "user": self.other.pk, "unit": "g",
        })
        self.assertRedirects(response, reverse("pantry:item-list"))
        item.refresh_from_db()
        self.assertEqual(item.quantity, Decimal("50.125"))
        self.assertEqual((item.user_id, item.product_id, item.unit), (self.user.pk, self.product.pk, "ml"))

    def test_quantity_overflow_does_not_change_existing_stock(self):
        item = PantryItem.objects.create(
            user=self.user, product=self.product, quantity=Decimal("9999999.999"), unit="ml",
        )
        response = self.client.post(reverse("pantry:item-add"), {"product": self.product.pk, "quantity": "1"})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].non_field_errors())
        item.refresh_from_db()
        self.assertEqual(item.quantity, Decimal("9999999.999"))

    def test_foreign_items_cannot_be_read_edited_or_deleted(self):
        for action in ("edit", "delete"):
            url = reverse(f"pantry:item-{action}", args=[self.foreign_item.pk])
            self.assertEqual(self.client.get(url).status_code, 404)
            self.assertEqual(self.client.post(url, {"quantity": "10", "product": self.product.pk}).status_code, 404)
        self.foreign_item.refresh_from_db()
        self.assertEqual(self.foreign_item.quantity, 2)

    def test_delete_requires_confirmation_post_and_csrf(self):
        item = PantryItem.objects.create(user=self.user, product=self.product, quantity=100, unit="ml")
        url = reverse("pantry:item-delete", args=[item.pk])
        self.assertContains(self.client.get(url), "Mleko")
        self.assertTrue(PantryItem.objects.filter(pk=item.pk).exists())
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        for target in (url, reverse("pantry:item-add"), reverse("pantry:item-edit", args=[item.pk])):
            self.assertEqual(client.post(target, {"product": self.product.pk, "quantity": "1"}).status_code, 403)
        self.assertRedirects(self.client.post(url), reverse("pantry:item-list"))
        self.assertFalse(PantryItem.objects.filter(pk=item.pk).exists())
        self.assertTrue(PantryItem.objects.filter(pk=self.foreign_item.pk).exists())
