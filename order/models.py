from django.conf import settings
from django.db import models
from book.models import Book


class Order(models.Model):
    STATUS_CHOICES = [
        ("new", "Новый"),
        ("processing", "В обработке"),
        ("completed", "Завершён"),
        ("cancelled", "Отменён"),
    ]

    DELIVERY_CHOICES = [
        ("pickup", "Самовывоз"),
        ("courier", "Курьером"),
    ]

    PICKUP_TYPE_CHOICES = [
        ("store", "В магазине"),
        ("point", "В пункте выдачи"),
    ]

    PAYMENT_CHOICES = [
        ("sbp", "Через СБП"),
        ("card", "Картой на сайте"),
        ("receive", "При получении"),
    ]

    user = models.ForeignKey(
        "users.User",
        on_delete=models.CASCADE,
        related_name="orders",
        verbose_name="Пользователь"
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="new",
        verbose_name="Статус"
    )
    total_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        verbose_name="Общая сумма"
    )

    delivery_method = models.CharField(
        max_length=20,
        choices=DELIVERY_CHOICES,
        blank=True,
        default="",
        verbose_name="Способ получения"
    )
    pickup_type = models.CharField(
        max_length=20,
        choices=PICKUP_TYPE_CHOICES,
        blank=True,
        default="",
        verbose_name="Тип самовывоза"
    )
    pickup_location = models.CharField(
        max_length=255,
        blank=True,
        default="",
        verbose_name="Точка получения"
    )
    street_house = models.CharField(
        max_length=255,
        blank=True,
        default="",
        verbose_name="Улица и номер дома"
    )
    apartment = models.CharField(
        max_length=50,
        blank=True,
        default="",
        verbose_name="Квартира"
    )
    courier_comment = models.TextField(
        blank=True,
        default="",
        verbose_name="Комментарий для курьера"
    )
    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_CHOICES,
        blank=True,
        default="",
        verbose_name="Способ оплаты"
    )
    full_name = models.CharField(
        max_length=255,
        blank=True,
        default="",
        verbose_name="ФИО"
    )
    email = models.EmailField(
        blank=True,
        default="",
        verbose_name="Электронная почта"
    )
    phone = models.CharField(
        max_length=30,
        blank=True,
        default="",
        verbose_name="Телефон"
    )
    total_quantity = models.PositiveIntegerField(
        default=0,
        verbose_name="Количество товаров"
    )
    discount_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        verbose_name="Скидка"
    )
    promo_code = models.CharField(
        max_length=50,
        blank=True,
        default="",
        verbose_name="Промокод"
    )

    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")

    is_paid = models.BooleanField(default=False, verbose_name="Оплачен")
    paid_at = models.DateTimeField(null=True, blank=True, verbose_name="Дата оплаты")

    class Meta:
        verbose_name = "Заказ"
        verbose_name_plural = "Заказы"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Заказ #{self.id}"


class OrderItem(models.Model):
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="items",
        verbose_name="Заказ"
    )
    book = models.ForeignKey(
        "book.Book",
        on_delete=models.PROTECT,
        related_name="order_items",
        verbose_name="Книга"
    )
    quantity = models.IntegerField(verbose_name="Количество")
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Цена за единицу")

    class Meta:
        verbose_name = "Позиция заказа"
        verbose_name_plural = "Позиции заказа"

    def __str__(self):
        return f"{self.book.title} x {self.quantity}"


class Cart(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="cart",
        verbose_name="Пользователь"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Корзина"
        verbose_name_plural = "Корзины"

    def __str__(self):
        return f"Корзина пользователя {self.user.email}"

    def total_quantity(self):
        return sum(item.quantity for item in self.items.all())

    def total_price(self):
        return sum(item.total_price() for item in self.items.all())


class CartItem(models.Model):
    cart = models.ForeignKey(
        Cart,
        on_delete=models.CASCADE,
        related_name="items",
        verbose_name="Корзина"
    )
    book = models.ForeignKey(
        Book,
        on_delete=models.CASCADE,
        related_name="cart_items",
        verbose_name="Книга"
    )
    quantity = models.PositiveIntegerField(default=1, verbose_name="Количество")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Товар в корзине"
        verbose_name_plural = "Товары в корзине"
        unique_together = ("cart", "book")

    def __str__(self):
        return f"{self.book.title} ({self.quantity})"

    def total_price(self):
        return self.book.price * self.quantity