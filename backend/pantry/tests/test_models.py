from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from pantry.models import PantryItem, Product


class PantryModelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user(
            "jan", "jan@example.com", "secure-Password12"
        )
        cls.product = Product.objects.create(name="Mleko", default_unit="ml")

    def test_unique_normalized_product_name(self):
        other = Product(name="  mleko  ", default_unit="ml")
        with self.assertRaises(ValidationError):
            other.save()

    def test_pantry_requires_compatible_unit(self):
        item = PantryItem(
            user=self.user, product=self.product,
            quantity=Decimal("100.000"), unit="g",
        )
        with self.assertRaises(ValidationError):
            item.full_clean()

    def test_pantry_quantity_must_be_positive(self):
        item = PantryItem(
            user=self.user, product=self.product,
            quantity=Decimal("0.000"), unit="ml",
        )
        with self.assertRaises(ValidationError):
            item.save()

    def test_only_one_pantry_item_per_user_product(self):
        PantryItem.objects.create(
            user=self.user, product=self.product,
            quantity=Decimal("100.000"), unit="ml",
        )
        with self.assertRaises(ValidationError):
            PantryItem.objects.create(
                user=self.user, product=self.product,
                quantity=Decimal("200.000"), unit="ml",
            )
