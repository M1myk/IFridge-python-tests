from django.test import TestCase
from rest_framework import serializers

from pantry.models import Product
from pantry.serializers import ProductSerializer


class ProductSerializerTests(TestCase):
    def test_manual_serializer_represents_product(self):
        product = Product.objects.create(name="Mleko", default_unit="ml", aliases=["mleczko"])
        serializer = ProductSerializer(product)

        self.assertIsInstance(serializer, serializers.Serializer)
        self.assertNotIsInstance(serializer, serializers.ModelSerializer)
        self.assertEqual(serializer.data["id"], product.pk)
        self.assertEqual(serializer.data["name"], "Mleko")
        self.assertEqual(serializer.data["default_unit"], "ml")
        self.assertEqual(serializer.data["aliases"], ["mleczko"])
        self.assertFalse(serializer.data["is_pantry_staple"])
        self.assertIn("created_at", serializer.data)

    def test_create_normalizes_name_and_ignores_read_only_fields(self):
        serializer = ProductSerializer(data={
            "id": 123456, "name": "  Mąka   pszenna  ", "default_unit": "g",
            "is_pantry_staple": True, "created_at": "2000-01-01T00:00:00Z",
        })

        self.assertTrue(serializer.is_valid(), serializer.errors)
        product = serializer.save()
        product.refresh_from_db()
        self.assertEqual(product.name, "Mąka pszenna")
        self.assertEqual(product.aliases, [])
        self.assertFalse(product.is_pantry_staple)
        self.assertNotEqual(product.pk, 123456)
        self.assertNotEqual(product.created_at.year, 2000)

    def test_partial_update_preserves_other_fields_and_staple_flag(self):
        product = Product.objects.create(name="Sól", default_unit="g", is_pantry_staple=True)
        serializer = ProductSerializer(product, data={"aliases": ["sól kuchenna"], "is_pantry_staple": False}, partial=True)

        self.assertTrue(serializer.is_valid(), serializer.errors)
        serializer.save()
        product.refresh_from_db()
        self.assertEqual(product.aliases, ["sól kuchenna"])
        self.assertEqual(product.name, "Sól")
        self.assertTrue(product.is_pantry_staple)

    def test_rejects_invalid_input(self):
        for data, field in [
            ({"default_unit": "g"}, "name"),
            ({"name": "  ", "default_unit": "g"}, "name"),
            ({"name": "Mleko", "default_unit": "kg"}, "default_unit"),
            ({"name": "Mleko", "default_unit": "ml", "aliases": "mleczko"}, "aliases"),
        ]:
            with self.subTest(data=data):
                serializer = ProductSerializer(data=data)
                self.assertFalse(serializer.is_valid())
                self.assertIn(field, serializer.errors)

    def test_rejects_duplicate_normalized_name_without_mutating_instance(self):
        Product.objects.create(name="Mleko", default_unit="ml")
        product = Product.objects.create(name="Woda", default_unit="ml")
        serializer = ProductSerializer(product, data={"name": "  MLEKO "}, partial=True)

        self.assertFalse(serializer.is_valid())
        self.assertIn("non_field_errors", serializer.errors)
        self.assertEqual(product.name, "Woda")
        product.refresh_from_db()
        self.assertEqual(product.name, "Woda")
