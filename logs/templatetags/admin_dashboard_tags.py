from django import template
from django.db.models import Sum, Count
from django.utils import timezone

from book.models import Book, Category, Author, Review, PromoCode
from order.models import Order, OrderItem
from users.models import User, Role
from logs.models import AuditLog

register = template.Library()


@register.simple_tag
def get_admin_dashboard_stats():
    total_revenue = (
        Order.objects
        .filter(is_paid=True)
        .aggregate(total=Sum("total_amount"))
        .get("total") or 0
    )

    today = timezone.localdate()

    today_orders = Order.objects.filter(created_at__date=today).count()

    return {
        "books_count": Book.objects.count(),
        "categories_count": Category.objects.count(),
        "authors_count": Author.objects.count(),
        "reviews_count": Review.objects.count(),

        "orders_count": Order.objects.count(),
        "today_orders": today_orders,
        "paid_orders": Order.objects.filter(is_paid=True).count(),
        "new_orders": Order.objects.filter(status="new").count(),
        "total_revenue": total_revenue,

        "users_count": User.objects.count(),
        "roles_count": Role.objects.count(),

        "active_promos": PromoCode.objects.filter(is_active=True).count(),
        "low_stock_books": Book.objects.filter(stock__lte=5).count(),
    }


@register.simple_tag
def get_recent_audit_logs(limit=8):
    return (
        AuditLog.objects
        .select_related("user")
        .order_by("-created_at")[:limit]
    )


@register.simple_tag
def get_recent_orders(limit=5):
    return (
        Order.objects
        .select_related("user")
        .order_by("-created_at")[:limit]
    )