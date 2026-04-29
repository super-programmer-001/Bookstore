from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from .services import get_recommendations_for_user, explain_recommendation


@login_required
def recommendations_view(request):
    recommendations, user_books = get_recommendations_for_user(request.user, top_k=6)

    data = []
    for book in recommendations:
        data.append({
            "book": book,
            "reason": explain_recommendation(user_books, book)
        })

    return render(request, "recommendations/recommendations.html", {
        "recommendations": data,
        "user_books": user_books,
    })