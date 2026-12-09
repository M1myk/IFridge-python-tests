import json
from copy import deepcopy
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from ai_integration.services import GenerationError, generate_recipes, request_candidates
from pantry.models import PantryItem, Product
from recipes.models import Recipe


class GeminiTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("ai-user", "ai@example.com")
        self.product = Product.objects.create(name="Mleko", default_unit="ml")
        PantryItem.objects.create(user=self.user, product=self.product, quantity=100, unit="ml")
        self.candidate = {
            "title": "Ciepłe mleko", "description": "Mleko na śniadanie.",
            "category": "breakfast", "total_time_minutes": 5, "servings": 1,
            "ingredients": [{"name": "Mleko", "quantity": "150", "unit": "ml", "is_optional": False}],
            "instructions": [{"step": 1, "text": "Podgrzej mleko."}],
        }

    def generate(self, candidates=None):
        data = {"recipes": candidates if candidates is not None else [
            {**deepcopy(self.candidate), "title": f"Przepis {index}"} for index in range(3)
        ]}
        with patch("ai_integration.services.request_candidates", return_value=json.dumps(data)):
            return generate_recipes(user=self.user, category="breakfast", time_filter="short")

    def test_saves_and_reuses_valid_recipe_and_calculates_missing(self):
        result = self.generate()
        self.assertEqual(len(result), 3)
        self.assertEqual(result[0].missing[0].quantity, 50)
        self.assertEqual(result[0].ingredients[0].product_id, self.product.pk)
        self.generate()
        self.assertEqual(Recipe.objects.count(), 3)

    def test_unmatched_product_is_missing_and_not_created_in_catalog(self):
        self.candidate["ingredients"][0]["name"] = "Napój owsiany"
        match = self.generate()[0]
        self.assertEqual(match.missing[0].quantity, 150)
        self.assertIsNone(match.ingredients[0].product_id)
        self.assertEqual(Product.objects.count(), 1)

    def test_invalid_quantity_unit_time_and_steps_do_not_persist(self):
        for field, value in (("quantity", "-1"), ("quantity", "NaN"), ("unit", "g")):
            with self.subTest(field=field, value=value):
                original = self.candidate["ingredients"][0][field]
                self.candidate["ingredients"][0][field] = value
                with self.assertRaises(GenerationError):
                    self.generate()
                self.candidate["ingredients"][0][field] = original
        self.candidate["total_time_minutes"] = 25
        with self.assertRaises(GenerationError):
            self.generate()
        self.assertFalse(Recipe.objects.exists())

    def test_bad_json_and_empty_stock(self):
        with patch("ai_integration.services.request_candidates", return_value="not json"):
            with self.assertRaises(GenerationError):
                generate_recipes(user=self.user)
        PantryItem.objects.all().delete()
        with patch("ai_integration.services.request_candidates") as api:
            with self.assertRaises(GenerationError):
                generate_recipes(user=self.user)
            api.assert_not_called()

    @override_settings(GEMINI_API_KEY="", GEMINI_MODEL="")
    def test_missing_configuration_is_safe(self):
        with self.assertRaisesMessage(GenerationError, "GEMINI_API_KEY"):
            request_candidates({})

    @override_settings(GEMINI_API_KEY="test-secret", GEMINI_MODEL="test-model")
    def test_transport_timeout_is_safe(self):
        with patch("ai_integration.services.genai.Client") as client:
            client.return_value.__enter__.return_value.models.generate_content.side_effect = TimeoutError("test-secret")
            with self.assertRaises(GenerationError) as caught:
                request_candidates({})
            self.assertNotIn("test-secret", str(caught.exception))

    def test_post_generates_but_get_does_not_call_ai(self):
        self.client.force_login(self.user)
        url = reverse("recipes:search")
        with patch("ai_integration.services.request_candidates", return_value=json.dumps({"recipes": [
            {**deepcopy(self.candidate), "title": f"Ciepłe mleko {i}"} for i in range(3)
        ]})) as api:
            self.assertEqual(self.client.get(url).status_code, 200)
            api.assert_not_called()
            response = self.client.post(url, {"category": "breakfast", "time_filter": "short"})
            self.assertContains(response, "Ciepłe mleko")
            self.assertContains(response, "50 ml")
            api.assert_called_once()
            self.assertNotIn("user", api.call_args.args[0])

    @override_settings(GEMINI_API_KEY="test-secret", GEMINI_MODEL="test-model")
    def test_sdk_receives_simple_json_schema_with_local_validation_preserved(self):
        from ai_integration.services import Candidates, generation_schema
        from pydantic import ValidationError

        schema = generation_schema()
        self.assertNotIn('"maxItems"', json.dumps(schema))
        self.assertNotIn('"additionalProperties"', json.dumps(schema))
        with patch("ai_integration.services.genai.Client") as client:
            generate = client.return_value.__enter__.return_value.models.generate_content
            generate.return_value.text = json.dumps({"recipes": [self.candidate]})
            request_candidates({})
            self.assertEqual(generate.call_args.kwargs["config"].response_json_schema, schema)
        self.candidate["ingredients"] = []
        with self.assertRaises(ValidationError):
            Candidates.model_validate({"recipes": [self.candidate]})


    @override_settings(GEMINI_API_KEY="test-secret", GEMINI_MODEL="test-model")
    def test_temporary_server_failure_reports_status_without_secrets(self):
        from google.genai import errors

        with patch("ai_integration.services.genai.Client") as client:
            generate = client.return_value.__enter__.return_value.models.generate_content
            generate.side_effect = errors.ServerError(503, {"error": {"message": "test-secret"}})
            with self.assertRaises(GenerationError) as caught:
                request_candidates({})
            self.assertIn("503", str(caught.exception))
            self.assertNotIn("test-secret", str(caught.exception))
            options = client.call_args.kwargs["http_options"].retry_options
            self.assertEqual(options.attempts, 2)
            self.assertIn(503, options.http_status_codes)
            self.assertNotIn(429, options.http_status_codes)
