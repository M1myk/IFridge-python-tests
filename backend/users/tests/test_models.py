from django.contrib import admin
from django.contrib.auth import get_user_model
from django.test import TestCase


class UserModelTests(TestCase):
    def test_custom_user_and_admin(self):
        User = get_user_model()
        self.assertEqual(User._meta.label, "users.User")
        self.assertIn(User, admin.site._registry)
        user = User.objects.create_user(
            username="anna", email="anna@example.com", password="secure-Password12"
        )
        self.assertTrue(user.check_password("secure-Password12"))
