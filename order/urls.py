from django.urls import path
from .views import (
    add_to_cart,
    cart_detail,
    increase_cart_item,
    decrease_cart_item,
    remove_from_cart,
    apply_cart_promo_code, remove_cart_promo_code, clear_cart, remove_selected_from_cart, checkout_view,
    order_success_view, order_history_view,
)

urlpatterns = [
    path("", cart_detail, name="cart_detail"),
    path("add/<int:book_id>/", add_to_cart, name="add_to_cart"),
    path("increase/<int:book_id>/", increase_cart_item, name="increase_cart_item"),
    path("decrease/<int:book_id>/", decrease_cart_item, name="decrease_cart_item"),
    path("remove/<int:book_id>/", remove_from_cart, name="remove_from_cart"),
    path("clear/", clear_cart, name="clear_cart"),
    path("remove-selected/", remove_selected_from_cart, name="remove_selected_from_cart"),
    path("promo/apply/", apply_cart_promo_code, name="apply_cart_promo_code"),
    path("promo/remove/", remove_cart_promo_code, name="remove_cart_promo_code"),
    path("checkout/", checkout_view, name="checkout"),
    path("success/<int:order_id>/", order_success_view, name="order_success"),
    path("history/", order_history_view, name="order_history"),
]