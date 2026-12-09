from django.test import TestCase
from django.urls import resolve, reverse

from pantry.models import Product
from pantry.views import ProductListView


class ProductListViewTests(TestCase):
    def test_root_route_renders_empty_catalog_with_base_template(self):
        url = reverse("pantry:product-list")
        self.assertEqual(url, "/")
        self.assertIs(resolve(url).func.view_class, ProductListView)

        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "base.html")
        self.assertTemplateUsed(response, "pantry/product_list.html")
        self.assertContains(response, "Brak produktów w katalogu")

    def test_catalog_reads_products_from_database_and_escapes_names(self):
        Product.objects.create(name="Mleko", default_unit=Product.Unit.MILLILITER)
        Product.objects.create(
            name="Sól", default_unit=Product.Unit.GRAM, is_pantry_staple=True
        )
        Product.objects.create(name="<script>alert(1)</script>", default_unit=Product.Unit.PIECE)

        response = self.client.get(reverse("pantry:product-list"))

        self.assertContains(response, "Mleko")
        self.assertContains(response, "Mililitry (ml)")
        self.assertContains(response, "Sól")
        self.assertContains(response, "<td>Tak</td>", html=True)
        self.assertContains(response, "&lt;script&gt;alert(1)&lt;/script&gt;")
        self.assertNotContains(response, "<script>")
        self.assertEqual(response.context["paginator"].count, 3)

    def test_catalog_paginates_database_results(self):
        Product.objects.bulk_create([
            Product(name=f"Produkt {index:02}", default_unit=Product.Unit.GRAM)
            for index in range(21)
        ])

        response = self.client.get(reverse("pantry:product-list"), {"page": 2})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Produkt 20")
        self.assertNotContains(response, "Produkt 00")
        self.assertContains(response, "Strona 2 z 2")
        self.assertEqual(len(response.context["products"]), 1)
