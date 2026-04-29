from .models import AuditLog

def create_audit_log(user, action, entity, entity_id=None, details=None):
    if user.is_authenticated:
        log_user = user
    else:
        log_user = None

    AuditLog.objects.create(
        user=log_user,
        action=action,
        entity=entity,
        entity_id=entity_id,
        details=details,
    )