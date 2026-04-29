from django.db.models import Sum, Count
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.utils import timezone
from datetime import timedelta

import book
from logs.services import create_audit_log
from .forms import OperatorBookForm
from book.models import Book, Review
from order.models import Order
from logs.models import AuditLog, RecommendationLog
from .decorators import role_required
import os
from datetime import datetime
from django.conf import settings
from django.core.management import call_command
from django.http import FileResponse, Http404

@role_required('Оператор', "Администратор")
def operator_panel(request):
    orders = Order.objects.select_related("user").order_by("-created_at")[:20]
    books = Book.objects.select_related("category", "author").order_by("title")[:20]

    context = {
        "orders": orders,
        "books": books,
    }
    return render(request, "staff_panel/operator_panel.html", context)

@role_required("Оператор", "Администратор")
def change_order_status(request, order_id):
    order_obj = get_object_or_404(Order, id=order_id)
    if request.method == "POST":
        status = request.POST.get("status")

        if status in dict(Order.STATUS_CHOICES):
            order_obj.status = status
            order_obj.save()
            create_audit_log(
                request.user,
                "Изменение статуса заказа",
                "Заказ",
                order_obj.id,
                f"Статус изменен на {order_obj.get_status_display()}"
            )
            messages.success(request, "Статус заказа изменен")

    return redirect("operator_panel")

@role_required("Оператор", "Администратор")
def change_book_stock(request, book_id):
    book = get_object_or_404(Book, id=book_id)
    if request.method == "POST":
        stock = request.POST.get("stock")

        if stock and stock.isdigit():
            book.stock = int(stock)
            book.save()
            create_audit_log(
                request.user,
                "Изменение остатка книги",
                "Книга",
                book.id,
                f"Новый остаток: {book.stock}"
            )
            messages.success(request, "Количество книги обновлено")

    return redirect("operator_panel")


@role_required("Руководитель", "Администратор")
def manager_panel(request):
    total_orders = Order.objects.count()
    completed_orders = Order.objects.filter(status="completed").count()
    new_orders = Order.objects.filter(status="new").count()
    old_new_orders = Order.objects.filter(
        status="new",
        created_at__lt=timezone.now() - timedelta(days=2)
    ).order_by("created_at")

    old_processing_orders = Order.objects.filter(
        status="processing",
        created_at__lt=timezone.now() - timedelta(days=5)
    ).order_by("created_at")

    total_revenue = Order.objects.aggregate(
        total=Sum("total_amount")
    )["total"] or 0

    total_books = Book.objects.count()
    low_stock_books = Book.objects.filter(stock__lte=3).order_by("stock")

    popular_books = (
        Book.objects
        .annotate(total_sold=Sum("order_items__quantity"))
        .filter(total_sold__isnull=False)
        .order_by("-total_sold")[:10]
    )

    reviews_count = Review.objects.count()

    avg_rating = 0
    if reviews_count > 0:
        avg_rating = round(Review.objects.aggregate(avg=Sum("rating"))["avg"] / reviews_count, 1)

    recent_logs = AuditLog.objects.select_related("user").order_by("-created_at")[:10]
    recommendation_logs = RecommendationLog.objects.select_related("user").order_by("-created_at")[:10]

    context = {
        "total_orders": total_orders,
        "completed_orders": completed_orders,
        "new_orders": new_orders,
        "total_revenue": total_revenue,
        "total_books": total_books,
        "low_stock_books": low_stock_books,
        "popular_books": popular_books,
        "reviews_count": reviews_count,
        "avg_rating": avg_rating,
        "recent_logs": recent_logs,
        "recommendation_logs": recommendation_logs,
        "old_new_orders": old_new_orders,
        "old_processing_orders": old_processing_orders,
    }

    return render(request, "staff_panel/manager_panel.html", context)


@role_required("Оператор", "Администратор")
def operator_book_create(request):
    if request.method == "POST":
        form = OperatorBookForm(request.POST, request.FILES)

        if form.is_valid():
            form.save()
            book = form.save()
            create_audit_log(
                request.user,
                "Создание книги",
                "Книга",
                book.id,
                f"Создана книга: {book.title}"
            )
            messages.success(request, "Книга успешно добавлена.")
            return redirect("operator_panel")
    else:
        form = OperatorBookForm()

    return render(request, "staff_panel/operator_book_form.html", {
        "form": form,
        "title": "Добавление книги"
    })


@role_required("Оператор", "Администратор")
def operator_book_edit(request, book_id):
    book = get_object_or_404(Book, id=book_id)

    if request.method == "POST":
        form = OperatorBookForm(request.POST, request.FILES, instance=book)

        if form.is_valid():
            form.save()
            book = form.save()
            create_audit_log(
                request.user,
                "Редактирование книги",
                "Книга",
                book.id,
                f"Отредактирована книга: {book.title}"
            )
            messages.success(request, "Книга успешно обновлена.")
            return redirect("operator_panel")
    else:
        form = OperatorBookForm(instance=book)

    return render(request, "staff_panel/operator_book_form.html", {
        "form": form,
        "title": "Редактирование книги"
    })


@role_required("Администратор")
def admin_backup_panel(request):
    backup_dir = os.path.join(settings.BASE_DIR, "backups")
    os.makedirs(backup_dir, exist_ok=True)

    if request.method == "POST":
        filename = f"backup_{datetime.now().strftime('%Y_%m_%d_%H_%M_%S')}.json"
        filepath = os.path.join(backup_dir, filename)

        with open(filepath, "w", encoding="utf-8") as file:
            call_command(
                "dumpdata",
                exclude=["contenttypes", "auth.permission"],
                indent=2,
                stdout=file
            )
        create_audit_log(
            request.user,
            "Создание резервной копии",
            "Backup",
            None,
            f"Создан файл резервной копии: {filename}"
        )
        messages.success(request, "Резервная копия успешно создана.")
        return redirect("admin_backup_panel")

    backups = []
    for filename in os.listdir(backup_dir):
        if filename.endswith(".json"):
            filepath = os.path.join(backup_dir, filename)
            backups.append({
                "name": filename,
                "size": round(os.path.getsize(filepath) / 1024, 2),
                "created": datetime.fromtimestamp(os.path.getctime(filepath)),
            })

    backups.sort(key=lambda x: x["created"], reverse=True)

    return render(request, "staff_panel/admin_backup_panel.html", {
        "backups": backups
    })


@role_required("Администратор")
def download_backup(request, filename):
    backup_dir = os.path.join(settings.BASE_DIR, "backups")
    filepath = os.path.join(backup_dir, filename)

    if not os.path.exists(filepath):
        raise Http404("Файл резервной копии не найден")

    return FileResponse(
        open(filepath, "rb"),
        as_attachment=True,
        filename=filename
    )