from django.urls import path
from .views import (
    operator_panel,
    manager_panel,
    change_order_status,
    change_book_stock,
    operator_book_create,
    operator_book_edit,
    admin_backup_panel,
    download_backup,
)

urlpatterns = [
    path("operator/", operator_panel, name="operator_panel"),
    path("manager/", manager_panel, name="manager_panel"),
    path("order/<int:order_id>/status/", change_order_status, name="change_order_status"),
    path("book/<int:book_id>/stock/", change_book_stock, name="change_book_stock"),
    path("books/create/", operator_book_create, name="operator_book_create"),
    path("books/<int:book_id>/edit/", operator_book_edit, name="operator_book_edit"),
    path("backups/", admin_backup_panel, name="admin_backup_panel"),
    path("backups/downolad/<str:filename>/", download_backup, name="download_backup"),
]
