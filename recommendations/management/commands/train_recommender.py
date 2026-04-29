from django.core.management.base import BaseCommand
from recommendations.ml_model import BookRecommender


class Command(BaseCommand):
    help = "Обучение модели рекомендаций книг"

    def handle(self, *args, **options):
        recommender = BookRecommender()
        recommender.fit()
        recommender.save()
        self.stdout.write(self.style.SUCCESS("Модель рекомендаций успешно обучена и сохранена."))