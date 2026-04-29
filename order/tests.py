from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model

from book.models import Category, Author, Book, PromoCode, PromoCodeUsage
from order.models import Cart, CartItem, Order, OrderItem
from users.models import Role

User = get_user_model()


class OrderTests(TestCase):
    def setUp(self):
        self.role = Role.objects.create(name="Клиент")
        self.user = User.objects.create_user(
            email="test@example.com",
            username="testuser",
            password="12345678",
            first_name="Иван",
            last_name="Иванов",
            full_name="Иванов Иван",
            role=self.role,
        )

        self.category = Category.objects.create(name="Роман")
        self.author = Author.objects.create(full_name="Лев Толстой")

        self.book = Book.objects.create(
            title="Война и мир",
            author=self.author,
            category=self.category,
            price=Decimal("1000.00"),
            stock=10,
            cover_type="hard",
            pages=500,
            weight=800,
            publisher="Эксмо"
        )

        self.client.login(email="test@example.com", password="12345678")

    def test_cart_page_opens(self):
        response = self.client.get(reverse("cart_detail"))
        self.assertEqual(response.status_code, 200)

    def test_add_to_cart(self):
        self.client.post(reverse("add_to_cart", args=[self.book.id]))
        cart = Cart.objects.get(user=self.user)
        item = CartItem.objects.get(cart=cart, book=self.book)
        self.assertEqual(item.quantity, 1)

    def test_increase_cart_item(self):
        cart = Cart.objects.create(user=self.user)
        item = CartItem.objects.create(cart=cart, book=self.book, quantity=1)

        self.client.get(reverse("increase_cart_item", args=[self.book.id]))
        item.refresh_from_db()

        self.assertEqual(item.quantity, 2)

    def test_decrease_cart_item(self):
        cart = Cart.objects.create(user=self.user)
        item = CartItem.objects.create(cart=cart, book=self.book, quantity=2)

        self.client.get(reverse("decrease_cart_item", args=[self.book.id]))
        item.refresh_from_db()

        self.assertEqual(item.quantity, 1)

    def test_remove_from_cart(self):
        cart = Cart.objects.create(user=self.user)
        CartItem.objects.create(cart=cart, book=self.book, quantity=1)

        self.client.get(reverse("remove_from_cart", args=[self.book.id]))

        self.assertEqual(CartItem.objects.filter(cart=cart, book=self.book).count(), 0)

    def test_clear_cart(self):
        cart = Cart.objects.create(user=self.user)
        CartItem.objects.create(cart=cart, book=self.book, quantity=1)

        self.client.post(reverse("clear_cart"))

        self.assertEqual(CartItem.objects.filter(cart=cart).count(), 0)

    def test_apply_promo_code(self):
        promo = PromoCode.objects.create(code="SALE10", percent=10, is_active=True)

        self.client.post(reverse("apply_cart_promo_code"), {
            "promo_code": "SALE10"
        })

        usage = PromoCodeUsage.objects.filter(user=self.user, promo_code=promo).exists()
        self.assertTrue(usage)

    def test_checkout_creates_order(self):
        cart = Cart.objects.create(user=self.user)
        CartItem.objects.create(cart=cart, book=self.book, quantity=2)

        response = self.client.post(reverse("checkout"), {
            "delivery_method": "courier",
            "street_house": "Ленина 10",
            "apartment": "15",
            "courier_comment": "Позвонить заранее",
            "payment_method": "card",
            "full_name": "Иванов Иван Иванович",
            "email": "test@example.com",
            "phone": "+79999999999",
        })

        self.assertEqual(Order.objects.filter(user=self.user).count(), 1)
        self.assertEqual(OrderItem.objects.count(), 1)
        self.assertEqual(response.status_code, 302)

    def test_checkout_decreases_book_stock(self):
        cart = Cart.objects.create(user=self.user)
        CartItem.objects.create(cart=cart, book=self.book, quantity=3)

        self.client.post(reverse("checkout"), {
            "delivery_method": "courier",
            "street_house": "Ленина 10",
            "apartment": "15",
            "courier_comment": "Позвонить заранее",
            "payment_method": "card",
            "full_name": "Иванов Иван Иванович",
            "email": "test@example.com",
            "phone": "+79999999999",
        })

        self.book.refresh_from_db()
        self.assertEqual(self.book.stock, 7)

    def test_paid_order_deactivates_promo(self):
        promo = PromoCode.objects.create(code="SALE10", percent=10, is_active=True)
        PromoCodeUsage.objects.create(user=self.user, promo_code=promo)

        cart = Cart.objects.create(user=self.user)
        CartItem.objects.create(cart=cart, book=self.book, quantity=1)

        self.client.post(reverse("checkout"), {
            "delivery_method": "courier",
            "street_house": "Ленина 10",
            "apartment": "15",
            "courier_comment": "Позвонить заранее",
            "payment_method": "card",
            "full_name": "Иванов Иван Иванович",
            "email": "test@example.com",
            "phone": "+79999999999",
        })

        promo.refresh_from_db()
        self.assertFalse(promo.is_active)