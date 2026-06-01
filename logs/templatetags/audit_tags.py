from django import template

from logs.models import AuditLog

register = template.Library()


@register.simple_tag
def get_recent_audit_logs(limit=10):
    return AuditLog.objects.select_related("user").order_by("-created_at")[:limit]