from django.db import models


class RecommendationLog(models.Model):
    user = models.ForeignKey(
        "users.User",
        on_delete=models.CASCADE,
        related_name="recommendation_logs",
        verbose_name="Пользователь"
    )
    source = models.CharField(max_length=255, verbose_name="Источник")
    result_json = models.TextField(verbose_name="Результат JSON")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")

    class Meta:
        verbose_name = "Лог рекомендации"
        verbose_name_plural = "Логи рекомендаций"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Recommendation #{self.id} for {self.user}"


class AuditLog(models.Model):
    user = models.ForeignKey(
        "users.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_logs",
        verbose_name="Пользователь"
    )
    action = models.CharField(max_length=255, verbose_name="Действие")
    entity = models.CharField(max_length=255, verbose_name="Сущность")
    entity_id = models.IntegerField(null=True, blank=True, verbose_name="ID сущности")
    details = models.TextField(null=True, blank=True, verbose_name="Детали")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")

    class Meta:
        verbose_name = "Лог аудита"
        verbose_name_plural = "Логи аудита"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.action} - {self.entity}"