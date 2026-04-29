# ML-модуль
import os
import joblib

from django.conf import settings
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from book.models import Book

MODEL_DIR = os.path.join(settings.BASE_DIR, "ml_models")
MODEL_PATH = os.path.join(MODEL_DIR, "book_recommender.pkl")


class BookRecommender:
    def __init__(self):
        self.vectorizer = TfidfVectorizer()
        self.book_vectors = None
        self.book_ids = []
        self.book_texts = []

    def build_book_text(self, book):
        parts = [
            book.title or "",
            book.category.name if book.category else "",
            book.author.full_name if getattr(book, "author", None) else "",
            book.description or "",
        ]
        return " ".join(parts).strip().lower()

    def fit(self):
        books = Book.objects.select_related("category", "author").all()

        self.book_ids = [book.id for book in books]
        self.book_texts = [self.build_book_text(book) for book in books]

        if not self.book_texts:
            self.book_vectors = None
            return

        self.book_vectors = self.vectorizer.fit_transform(self.book_texts)

    def save(self):
        os.makedirs(MODEL_DIR, exist_ok=True)
        joblib.dump({
            "vectorizer": self.vectorizer,
            "book_vectors": self.book_vectors,
            "book_ids": self.book_ids,
        }, MODEL_PATH)

    def load(self):
        data = joblib.load(MODEL_PATH)
        self.vectorizer = data["vectorizer"]
        self.book_vectors = data["book_vectors"]
        self.book_ids = data["book_ids"]

    def is_trained(self):
        return os.path.exists(MODEL_PATH)

    def recommend(self, purchased_books, top_k=6):
        if not purchased_books or self.book_vectors is None:
            return []

        purchased_texts = [self.build_book_text(book) for book in purchased_books]
        user_vector = self.vectorizer.transform([" ".join(purchased_texts)])

        similarities = cosine_similarity(user_vector, self.book_vectors).flatten()

        purchased_ids = {book.id for book in purchased_books}
        user_category_ids = {book.category_id for book in purchased_books if book.category_id}
        user_author_ids = {book.author_id for book in purchased_books if getattr(book, "author_id", None)}

        all_books = {
            book.id: book
            for book in Book.objects.select_related("category", "author").filter(id__in=self.book_ids)
        }

        scored_books = []

        for idx, book_id in enumerate(self.book_ids):
            if book_id in purchased_ids:
                continue

            book = all_books.get(book_id)
            if not book:
                continue

            score = float(similarities[idx])

            if book.category_id in user_category_ids:
                score += 0.8

            if getattr(book, "author_id", None) in user_author_ids:
                score += 1.0

            if book.category_id not in user_category_ids and getattr(book, "author_id", None) not in user_author_ids:
                score -= 0.7

            scored_books.append((book, score))

        scored_books.sort(key=lambda x: x[1], reverse=True)

        result = []
        for book, score in scored_books:
            if score > 0:
                result.append(book)
            if len(result) == top_k:
                break

        return result