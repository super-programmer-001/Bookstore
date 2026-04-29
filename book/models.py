from django.conf import settings
from django.db import models


class Category(models.Model):
    name = models.CharField(max_length=150, unique=True, verbose_name="Название")

    class Meta:
        verbose_name = "Категория"
        verbose_name_plural = "Категории"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Author(models.Model):
    full_name = models.CharField(max_length=200, unique=True, verbose_name="ФИО автора")

    class Meta:
        verbose_name = "Автор"
        verbose_name_plural = "Авторы"
        ordering = ["full_name"]

    def __str__(self):
        return self.full_name


class Book(models.Model):
    COVER_CHOICES = [
        ("soft", "Мягкая обложка"),
        ("hard", "Твёрдая обложка"),
    ]

    title = models.CharField(max_length=255, verbose_name="Название")
    author = models.ForeignKey(
        Author,
        on_delete=models.PROTECT,
        related_name="books",
        verbose_name="Автор",
    )
    description = models.TextField(blank=True, null=True, verbose_name="Описание")
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Цена")
    stock = models.IntegerField(default=0, verbose_name="Остаток")
    image = models.ImageField(upload_to="books/", blank=True, null=True, verbose_name="Изображение")
    cover_type = models.CharField(
        max_length=10,
        choices=COVER_CHOICES,
        default="soft",
        verbose_name="Тип обложки"
    )
    pages = models.PositiveIntegerField(default=0, verbose_name="Количество страниц")
    weight = models.PositiveIntegerField(default=0, verbose_name="Вес, г")
    publisher = models.CharField(max_length=255, blank=True, null=True, verbose_name="Издательство")
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="books",
        verbose_name="Категория"
    )

    class Meta:
        verbose_name = "Книга"
        verbose_name_plural = "Книги"
        ordering = ["title"]

    def __str__(self):
        return f"{self.title} — {self.author}"


class PromoCode(models.Model):
    code = models.CharField(max_length=50, unique=True, verbose_name="Промокод")
    percent = models.PositiveIntegerField(verbose_name="Скидка в процентах")
    is_active = models.BooleanField(default=True, verbose_name="Активен")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Промокод"
        verbose_name_plural = "Промокоды"

    def __str__(self):
        return f"{self.code} ({self.percent}%)"


class PromoCodeUsage(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="promo_usage",
        verbose_name="Пользователь"
    )
    promo_code = models.ForeignKey(
        PromoCode,
        on_delete=models.CASCADE,
        related_name="usages",
        verbose_name="Промокод"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Использование промокода"
        verbose_name_plural = "Использования промокодов"

    def __str__(self):
        return f"{self.user.email} - {self.promo_code.code}"


class Review(models.Model):
    RATING_CHOICES = [
        (1, "1"),
        (2, "2"),
        (3, "3"),
        (4, "4"),
        (5, "5"),
    ]

    user = models.ForeignKey(
        "users.User",
        on_delete=models.CASCADE,
        related_name="reviews",
        verbose_name="Пользователь"
    )
    book = models.ForeignKey(
        "Book",
        on_delete=models.CASCADE,
        related_name="reviews",
        verbose_name="Книга"
    )
    rating = models.PositiveIntegerField(choices=RATING_CHOICES, verbose_name="Оценка")
    text = models.TextField(
        blank=True,
        null=True,
        verbose_name="Отзыв"
    )
    created_at = models.DateTimeField(auto_now=True, verbose_name="Дата создания")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата обновления")

    class Meta:
        verbose_name = "Отзыв"
        verbose_name_plural = "Отзывы"
        unique_together = ("user", "book")
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.user} - {self.book} ({self.rating})"