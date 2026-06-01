# from django.contrib import admin
# from .models import AuditLog, RecommendationLog
#
#
# @admin.register(AuditLog)
# class AuditLogAdmin(admin.ModelAdmin):
#     list_display = ("id", "user", "action", "entity", "entity_id", "created_at")
#     list_filter = ("action", "entity", "created_at")
#     search_fields = ("user__email", "action", "entity", "details")
#     readonly_fields = ("user", "action", "entity", "entity_id", "details", "created_at")
#
#
# @admin.register(RecommendationLog)
# class RecommendationLogAdmin(admin.ModelAdmin):
#     list_display = ("id", "user", "source", "created_at")
#     list_filter = ("source", "created_at")
#     search_fields = ("user__email", "source", "result_json")
#     readonly_fields = ("user", "source", "result_json", "created_at")


