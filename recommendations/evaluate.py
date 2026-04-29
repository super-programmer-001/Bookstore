from collections import defaultdict

from order.models import OrderItem
from .ml_model import BookRecommender


def evaluate_recommender(top_k=5):
    recommender = BookRecommender()

    if not recommender.is_trained():
        recommender.fit()
        recommender.save()

    recommender.load()

    user_books = defaultdict(list)

    items = (
        OrderItem.objects
        .select_related("order", "book", "book__category", "book__author")
        .order_by("order__created_at")
    )

    for item in items:
        user_books[item.order.user_id].append(item.book)

    precisions = []
    recalls = []

    for user_id, books in user_books.items():
        unique_books = []
        seen = set()

        for book in books:
            if book.id not in seen:
                unique_books.append(book)
                seen.add(book.id)

        if len(unique_books) < 2:
            continue

        train_books = unique_books[:-1]
        test_book = unique_books[-1]

        recommendations = recommender.recommend(train_books, top_k=top_k)
        rec_ids = [book.id for book in recommendations]

        hit = 1 if test_book.id in rec_ids else 0

        precision = hit / top_k
        recall = hit / 1

        precisions.append(precision)
        recalls.append(recall)

    avg_precision = sum(precisions) / len(precisions) if precisions else 0
    avg_recall = sum(recalls) / len(recalls) if recalls else 0

    return {
        "precision_at_k": round(avg_precision, 4),
        "recall_at_k": round(avg_recall, 4),
    }