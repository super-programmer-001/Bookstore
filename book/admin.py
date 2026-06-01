from django.contrib import admin
from .models import Category, Book, PromoCode, PromoCodeUsage, Author, Review

admin.site.register(Category)
admin.site.register(Book)
admin.site.register(PromoCode)
# admin.site.register(PromoCodeUsage)
admin.site.register(Author)


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("id", "book", "user", "rating", "created_at")
    list_filter = ("rating", "created_at")
    search_fields = ("book__title", "user__email", "text")
