from django.contrib import admin
from .models import Order, OrderItem, Cart, CartItem
from django.contrib.auth.models import Group
from django.contrib.admin.sites import NotRegistered

import os
from datetime import datetime
from logs.services import create_audit_log
from django.conf import settings
from django.contrib import admin, messages
from django.core.management import call_command
from django.shortcuts import redirect, render
from django.urls import path
from logs.models import AuditLog
from django.db.models import Q
from users.models import User

admin.site.register(Order)
admin.site.register(OrderItem)
# admin.site.register(Cart)
# admin.site.register(CartItem)

try:
    admin.site.unregister(Group)
except NotRegistered:
    pass

def admin_audit_logs_panel(request):
    search_query = request.GET.get("q", "").strip()

    audit_logs = (
        AuditLog.objects
        .select_related("user")
        .order_by("-created_at")
    )

    if search_query:
        audit_logs = audit_logs.filter(
            Q(user__email__icontains=search_query) |
            Q(user__username__icontains=search_query) |
            Q(user__full_name__icontains=search_query) |
            Q(action__icontains=search_query) |
            Q(entity__icontains=search_query) |
            Q(details__icontains=search_query)
        )

    context = {
        **admin.site.each_context(request),
        "title": "Действия пользователей",
        "audit_logs": audit_logs,
        "search_query": search_query,
    }

    return render(request, "admin/audit_logs_panel.html", context)

def admin_user_block_panel(request):
    search_query = request.GET.get("q", "").strip()

    if request.method == "POST":
        user_id = request.POST.get("user_id")
        action = request.POST.get("action")

        try:
            selected_user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            messages.error(request, "Пользователь не найден.")
            return redirect("admin:user_block_panel")

        if selected_user == request.user:
            messages.error(request, "Нельзя заблокировать самого себя.")
            return redirect("admin:user_block_panel")

        if selected_user.is_superuser:
            messages.error(request, "Нельзя заблокировать суперпользователя.")
            return redirect("admin:user_block_panel")

        if action == "block":
            selected_user.is_active = False
            selected_user.save(update_fields=["is_active"])

            create_audit_log(
                request.user,
                "Блокировка пользователя",
                "Пользователь",
                selected_user.id,
                f"Заблокирован пользователь: {selected_user}"
            )

            messages.success(request, f"Пользователь {selected_user} заблокирован.")

        elif action == "unblock":
            selected_user.is_active = True
            selected_user.save(update_fields=["is_active"])

            create_audit_log(
                request.user,
                "Разблокировка пользователя",
                "Пользователь",
                selected_user.id,
                f"Разблокирован пользователь: {selected_user}"
            )

            messages.success(request, f"Пользователь {selected_user} разблокирован.")

        return redirect("admin:user_block_panel")

    users = User.objects.select_related("role").order_by("id")

    if search_query:
        users = users.filter(
            Q(email__icontains=search_query) |
            Q(username__icontains=search_query) |
            Q(full_name__icontains=search_query) |
            Q(role__name__icontains=search_query)
        )

    context = {
        **admin.site.each_context(request),
        "title": "Блокировка пользователей",
        "users": users,
        "search_query": search_query,
    }

    return render(request, "admin/user_block_panel.html", context)

def admin_backup_panel(request):
    backup_dir = os.path.join(settings.BASE_DIR, "backups")
    os.makedirs(backup_dir, exist_ok=True)

    if request.method == "POST":
        action = request.POST.get("action")

        if action == "create":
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
            return redirect("admin:backup_panel")

        if action == "restore":
            filename = request.POST.get("filename")

            if not filename or not filename.endswith(".json"):
                messages.error(request, "Некорректный файл резервной копии.")
                return redirect("admin:backup_panel")

            filepath = os.path.join(backup_dir, filename)

            if not os.path.exists(filepath):
                messages.error(request, "Файл резервной копии не найден.")
                return redirect("admin:backup_panel")

            safety_filename = f"before_restore_{datetime.now().strftime('%Y_%m_%d_%H_%M_%S')}.json"
            safety_filepath = os.path.join(backup_dir, safety_filename)

            try:
                with open(safety_filepath, "w", encoding="utf-8") as file:
                    call_command(
                        "dumpdata",
                        exclude=["contenttypes", "auth.permission"],
                        indent=2,
                        stdout=file
                    )

                call_command("flush", interactive=False, verbosity=0)
                call_command("loaddata", filepath)

                create_audit_log(
                    request.user,
                    "Восстановление из резервной копии",
                    "Backup",
                    None,
                    f"База восстановлена из файла: {filename}. Перед откатом создана копия: {safety_filename}"
                )

                messages.success(
                    request,
                    f"База данных успешно восстановлена из файла {filename}."
                )

            except Exception as error:
                messages.error(
                    request,
                    f"Ошибка при восстановлении резервной копии: {error}"
                )

            return redirect("admin:backup_panel")

        if action == "delete":
            filename = request.POST.get("filename")

            if not filename or not filename.endswith(".json"):
                messages.error(request, "Некорректный файл резервной копии.")
                return redirect("admin:backup_panel")

            filepath = os.path.join(backup_dir, filename)

            # Защита от удаления файлов вне папки backups
            backup_dir_abs = os.path.abspath(backup_dir)
            filepath_abs = os.path.abspath(filepath)

            if not filepath_abs.startswith(backup_dir_abs):
                messages.error(request, "Недопустимый путь к файлу.")
                return redirect("admin:backup_panel")

            if not os.path.exists(filepath_abs):
                messages.error(request, "Файл резервной копии не найден.")
                return redirect("admin:backup_panel")

            try:
                os.remove(filepath_abs)

                create_audit_log(
                    request.user,
                    "Удаление резервной копии",
                    "Backup",
                    None,
                    f"Удалён файл резервной копии: {filename}"
                )

                messages.success(request, f"Резервная копия {filename} удалена.")

            except Exception as error:
                messages.error(
                    request,
                    f"Ошибка при удалении резервной копии: {error}"
                )

            return redirect("admin:backup_panel")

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

    context = {
        **admin.site.each_context(request),
        "title": "Резервные копии",
        "backups": backups,
    }

    return render(request, "admin/backup_panel.html", context)


original_get_urls = admin.site.get_urls


def custom_get_urls():
    urls = original_get_urls()
    custom_urls = [
        path(
            "backup/",
            admin.site.admin_view(admin_backup_panel),
            name="backup_panel"
        ),
        path(
            "audit-logs/",
            admin.site.admin_view(admin_audit_logs_panel),
            name="audit_logs_panel"
        ),
        path(
            "user-block/",
            admin.site.admin_view(admin_user_block_panel),
            name="user_block_panel"
        ),
    ]
    return custom_urls + urls


admin.site.get_urls = custom_get_urls
admin.site.index_template = "admin/custom_index.html"