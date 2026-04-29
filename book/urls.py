from django.urls import path
from .views import home_view, book_detail_view

urlpatterns = [
    path("", home_view, name="home"),
    path("book/<int:book_id>/", book_detail_view, name="book_detail"),]