from django.test import SimpleTestCase
from django.urls import reverse


class OpenAPITests(SimpleTestCase):
    def test_swagger_and_schema_are_public_and_describe_custom_actions(self):
        ui = self.client.get(reverse("swagger-ui"))
        self.assertContains(ui, "SwaggerUIBundle")
        self.assertContains(ui, reverse("schema"))
        response = self.client.get(reverse("schema"), HTTP_ACCEPT="application/vnd.oai.openapi+json")
        self.assertEqual(response.status_code, 200)
        schema = response.json()
        paths = schema["paths"]
        for resource in ("products", "tags", "recipes", "ingredients", "pantry"):
            self.assertIn("post", paths[f"/api/v1/{resource}/"])
        favorite = paths["/api/v1/recipes/{id}/favorite/"]
        self.assertNotIn("requestBody", favorite["post"])
        self.assertEqual(set(favorite["post"]["responses"]), {"200", "201"})
        self.assertEqual(set(favorite["delete"]["responses"]), {"204"})
        self.assertEqual(
            paths["/api/v1/recipes/favorites/"]["get"]["responses"]["200"]
            ["content"]["application/json"]["schema"]["type"],
            "array",
        )
        self.assertIn("/api/v1/summary/", paths)
        self.assertIn("basicAuth", schema["components"]["securitySchemes"])
        self.assertIn("cookieAuth", schema["components"]["securitySchemes"])

    def test_documentation_does_not_make_data_endpoints_public(self):
        response = self.client.get(reverse("api-summary"))
        self.assertIn(response.status_code, (401, 403))
