
# Сервис рекомендаций
import json

from order.models import OrderItem
from logs.models import RecommendationLog
from .ml_model import BookRecommender


def get_user_purchased_books(user):
    items = (
        OrderItem.objects
        .filter(order__user=user)
        .select_related("book", "book__category", "book__author")
    )

    books = []
    seen = set()

    for item in items:
        if item.book.id not in seen:
            books.append(item.book)
            seen.add(item.book.id)

    return books


def explain_recommendation(user_books, recommended_book):
    user_categories = {book.category_id for book in user_books if book.category_id}
    user_authors = {book.author_id for book in user_books if getattr(book, "author_id", None)}

    same_category = recommended_book.category_id in user_categories
    same_author = getattr(recommended_book, "author_id", None) in user_authors

    if same_category and same_author:
        return "рекомендовано, потому что совпадают жанр и автор"
    if same_category:
        return "рекомендовано, потому что вам нравятся книги этого жанра"
    if same_author:
        return "рекомендовано, потому что вы покупали книги этого автора"
    return "рекомендовано на основе похожести ваших прошлых покупок"


def get_recommendations_for_user(user, top_k=6):
    purchased_books = get_user_purchased_books(user)

    if not purchased_books:
        return [], []

    recommender = BookRecommender()

    if not recommender.is_trained():
        recommender.fit()
        recommender.save()

    recommender.load()

    recommendations = recommender.recommend(purchased_books, top_k=top_k)

    result_json = []
    for book in recommendations:
        result_json.append({
            "id": book.id,
            "title": book.title,
            "author": book.author.full_name if getattr(book, "author", None) else "",
            "category": book.category.name if book.category else "",
        })

    RecommendationLog.objects.create(
        user=user,
        source="hybrid_ml_recommender",
        result_json=json.dumps(result_json, ensure_ascii=False)
    )

    return recommendations, purchased_books