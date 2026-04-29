from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model

from book.models import Category, Author, Book, Review
from users.models import Role

User = get_user_model()


class BookTests(TestCase):
    def setUp(self):
        self.role = Role.objects.create(name="Клиент")
        self.user = User.objects.create_user(
            email="test@example.com",
            username="testuser",
            password="12345678",
            first_name="Иван",
            last_name="Иванов",
            full_name="Иванов Иван",
            role=self.role
        )

        self.category = Category.objects.create(name="Роман")
        self.author = Author.objects.create(full_name="Достоевский")

        self.book = Book.objects.create(
            title="Преступление и наказание",
            author=self.author,
            category=self.category,
            price=Decimal("700.00"),
            stock=5,
            cover_type="hard",
            pages=400,
            weight=600,
            publisher="АСТ"
        )

    def test_home_page_opens(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)

    def test_home_page_uses_template(self):
        response = self.client.get(reverse("home"))
        self.assertTemplateUsed(response, "home.html")

    def test_home_page_shows_book_title(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, "Преступление и наказание")

    def test_home_page_shows_category(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, "Роман")

    def test_home_filter_by_query(self):
        response = self.client.get(reverse("home"), {"q": "Преступление"})
        self.assertContains(response, "Преступление и наказание")

    def test_home_filter_by_category(self):
        response = self.client.get(reverse("home"), {"category": str(self.category.id)})
        self.assertContains(response, "Преступление и наказание")

    def test_book_detail_page_opens(self):
        response = self.client.get(reverse("book_detail", args=[self.book.id]))
        self.assertEqual(response.status_code, 200)

    def test_book_detail_uses_template(self):
        response = self.client.get(reverse("book_detail", args=[self.book.id]))
        self.assertTemplateUsed(response, "book/book_detail.html")

    def test_book_detail_shows_author(self):
        response = self.client.get(reverse("book_detail", args=[self.book.id]))
        self.assertContains(response, "Достоевский")

    def test_authorized_user_can_add_review(self):
        self.client.login(email="test@example.com", password="12345678")

        response = self.client.post(reverse("book_detail", args=[self.book.id]), {
            "rating": 5,
            "text": "Отличная книга"
        })

        self.assertEqual(response.status_code, 302)
        self.assertTrue(Review.objects.filter(user=self.user, book=self.book).exists())