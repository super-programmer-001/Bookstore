from django.contrib import messages
from django.db.models import Avg
from django.shortcuts import render, get_object_or_404, redirect
from django.db.models import Q, Min, Max
from .models import Book, Category, Review
from .forms import ReviewForm
from logs.services import create_audit_log

def home_view(request):
    query = request.GET.get("q", "").strip()
    category_id = request.GET.get("category", "").strip()
    price_from = request.GET.get("price_from", "").strip()
    price_to = request.GET.get("price_to", "").strip()
    in_stock = request.GET.get("in_stock", "").strip()

    books = Book.objects.select_related("category", "author").all()
    categories = Category.objects.all()

    price_limits = Book.objects.aggregate(
        min_price=Min("price"),
        max_price=Max("price")
    )

    min_price = price_limits["min_price"]
    max_price = price_limits["max_price"]

    if query:
        books = books.filter(
            Q(title__icontains=query) | Q(author__full_name__icontains=query) | Q(category__name__icontains=query))

    if category_id:
        books = books.filter(category_id=category_id)

    if price_from:
        try:
            books = books.filter(price__gte=price_from)
        except ValueError:
            pass

    if price_to:
        try:
            books = books.filter(price__lte=price_to)
        except ValueError:
            pass

    if in_stock == "on":
        books = books.filter(stock__gt=0)

    context = {
        "books": books,
        "categories": categories,
        "query": query,
        "selected_category": category_id,
        "price_from": price_from,
        "price_to": price_to,
        "in_stock": in_stock,
        "min_price": min_price,
        "max_price": max_price,
    }
    return render(request, "home.html", context)


def book_detail_view(request, book_id):
    book = get_object_or_404(
        Book.objects.select_related("category", "author"),
        id=book_id
    )

    reviews = book.reviews.select_related("user").all()
    average_rating = reviews.aggregate(avg=Avg("rating"))["avg"]
    reviews_count = reviews.count()

    user_review = None
    form = None

    if request.user.is_authenticated:
        user_review = Review.objects.filter(user=request.user, book=book).first()

        if request.method == "POST":
            form = ReviewForm(request.POST, instance=user_review)
            if form.is_valid():
                review = form.save(commit=False)
                review.user = request.user
                review.book = book
                review.save()
                messages.success(request, "Отзыв сохранён")
                create_audit_log(
                    request.user,
                    "Добавление отзыва",
                    "Книга",
                    book.id,
                    f"Оценка {review.rating} для книги : {book.title}"
                )
                return redirect("book_detail", book_id=book.id)
        else:
            form = ReviewForm(instance=user_review)

    context = {
        "book": book,
        "reviews": reviews,
        "average_rating": average_rating,
        "reviews_count": reviews_count,
        "review_form": form,
        "user_review": user_review,
    }
    return render(request, "book/book_detail.html", context)