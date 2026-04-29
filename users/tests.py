from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model

from users.models import Role

User = get_user_model()


class UsersTests(TestCase):
    def setUp(self):
        self.role = Role.objects.create(name="Клиент")

    def test_register_page_opens(self):
        response = self.client.get(reverse("register_page"))
        self.assertEqual(response.status_code, 200)

    def test_register_page_uses_template(self):
        response = self.client.get(reverse("register_page"))
        self.assertTemplateUsed(response, "users/register.html")

    def test_register_page_creates_user(self):
        response = self.client.post(reverse("register_page"), {
            "email": "new@example.com",
            "username": "newuser",
            "first_name": "Иван",
            "last_name": "Петров",
            "patronymic": "Сергеевич",
            "password": "12345678",
            "password2": "12345678",
        })

        self.assertEqual(response.status_code, 302)
        self.assertTrue(User.objects.filter(email="new@example.com").exists())

    def test_login_page_opens(self):
        response = self.client.get(reverse("login_page"))
        self.assertEqual(response.status_code, 200)

    def test_login_page_uses_template(self):
        response = self.client.get(reverse("login_page"))
        self.assertTemplateUsed(response, "users/login.html")

    def test_login_page_logs_user_in(self):
        User.objects.create_user(
            email="user@example.com",
            username="user1",
            password="12345678",
            first_name="Иван",
            last_name="Иванов",
            full_name="Иванов Иван",
            role=self.role
        )

        response = self.client.post(reverse("login_page"), {
            "email": "user@example.com",
            "password": "12345678",
        })

        self.assertEqual(response.status_code, 302)

    def test_login_wrong_password(self):
        User.objects.create_user(
            email="user@example.com",
            username="user1",
            password="12345678",
            first_name="Иван",
            last_name="Иванов",
            full_name="Иванов Иван",
            role=self.role
        )

        response = self.client.post(reverse("login_page"), {
            "email": "user@example.com",
            "password": "wrongpass",
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Неверный email или пароль")