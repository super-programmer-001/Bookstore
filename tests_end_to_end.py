from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model

from book.models import Category, Author, Book
from order.models import Order
from users.models import Role

User = get_user_model()


class EndToEndTests(TestCase):
    def setUp(self):
        self.role = Role.objects.create(name="Клиент")
        self.category = Category.objects.create(name="Роман")
        self.author = Author.objects.create(full_name="Булгаков")

        self.book = Book.objects.create(
            title="Мастер и Маргарита",
            author=self.author,
            category=self.category,
            price=Decimal("900.00"),
            stock=10,
            cover_type="hard",
            pages=450,
            weight=650,
            publisher="АСТ"
        )

    def test_user_registration_scenario(self):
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

    def test_user_login_and_open_catalog(self):
        User.objects.create_user(
            email="user@example.com",
            username="user1",
            password="12345678",
            first_name="Иван",
            last_name="Иванов",
            full_name="Иванов Иван",
            role=self.role
        )

        self.client.post(reverse("login_page"), {
            "email": "user@example.com",
            "password": "12345678",
        })

        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Мастер и Маргарита")

    def test_add_book_to_cart_scenario(self):
        user = User.objects.create_user(
            email="user2@example.com",
            username="user2",
            password="12345678",
            first_name="Иван",
            last_name="Иванов",
            full_name="Иванов Иван",
            role=self.role
        )
        self.client.login(email="user2@example.com", password="12345678")

        self.client.post(reverse("add_to_cart", args=[self.book.id]))
        response = self.client.get(reverse("cart_detail"))

        self.assertContains(response, "Мастер и Маргарита")

    def test_checkout_full_scenario(self):
        user = User.objects.create_user(
            email="user3@example.com",
            username="user3",
            password="12345678",
            first_name="Иван",
            last_name="Иванов",
            full_name="Иванов Иван",
            role=self.role
        )
        self.client.login(email="user3@example.com", password="12345678")

        self.client.post(reverse("add_to_cart", args=[self.book.id]))

        response = self.client.post(reverse("checkout"), {
            "delivery_method": "courier",
            "street_house": "Ленина 5",
            "apartment": "12",
            "courier_comment": "Позвонить",
            "payment_method": "card",
            "full_name": "Иванов Иван Иванович",
            "email": "user3@example.com",
            "phone": "+79999999999",
        })

        self.assertEqual(response.status_code, 302)
        self.assertEqual(Order.objects.filter(user=user).count(), 1)

    def test_order_history_scenario(self):
        user = User.objects.create_user(
            email="user4@example.com",
            username="user4",
            password="12345678",
            first_name="Иван",
            last_name="Иванов",
            full_name="Иванов Иван",
            role=self.role
        )
        self.client.login(email="user4@example.com", password="12345678")

        self.client.post(reverse("add_to_cart", args=[self.book.id]))
        self.client.post(reverse("checkout"), {"delivery_method": "courier",
            "street_house": "Ленина 5",
            "apartment": "12",
            "courier_comment": "Позвонить",
            "payment_method": "card",
            "full_name": "Иванов Иван Иванович",
            "email": "user4@example.com",
            "phone": "+79999999999",
        })

        response = self.client.get(reverse("order_history"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Мастер и Маргарита")