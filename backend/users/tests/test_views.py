from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse


class AccountViewTests(TestCase):
    def registration_data(self):
        return {
            "username": "nowy", "email": "nowy@example.com",
            "password1": "Fridge-test-password-482!",
            "password2": "Fridge-test-password-482!",
        }

    def test_register_login_and_logout(self):
        response = self.client.post(reverse("users:register"), self.registration_data())
        self.assertRedirects(response, reverse("users:login"))
        user = get_user_model().objects.get(username="nowy")
        self.assertTrue(user.check_password(self.registration_data()["password1"]))
        response = self.client.post(reverse("users:login"), {
            "username": "nowy", "password": self.registration_data()["password1"],
        })
        self.assertRedirects(response, reverse("pantry:item-list"))
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)
        self.assertEqual(self.client.get(reverse("users:logout")).status_code, 405)
        self.assertRedirects(self.client.post(reverse("users:logout")), reverse("users:login"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_registration_rejects_duplicate_email_and_weak_password(self):
        data = self.registration_data()
        get_user_model().objects.create_user("existing", data["email"], "secret")
        response = self.client.post(reverse("users:register"), data)
        self.assertEqual(response.status_code, 200)
        self.assertIn("email", response.context["form"].errors)
        data.update(email="other@example.com", password1="123", password2="123")
        response = self.client.post(reverse("users:register"), data)
        self.assertIn("password2", response.context["form"].errors)
        self.assertEqual(get_user_model().objects.count(), 1)

    def test_login_rejects_invalid_password_and_external_redirect(self):
        get_user_model().objects.create_user("jan", "jan@example.com", "secret")
        response = self.client.post(reverse("users:login"), {"username": "jan", "password": "wrong"})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)
        response = self.client.post(reverse("users:login"), {
            "username": "jan", "password": "secret", "next": "https://example.com/",
        })
        self.assertRedirects(response, reverse("pantry:item-list"))

    def test_account_forms_require_csrf_token(self):
        client = Client(enforce_csrf_checks=True)
        for name in ("register", "login", "logout"):
            with self.subTest(name=name):
                self.assertEqual(client.post(reverse(f"users:{name}"), {}).status_code, 403)
