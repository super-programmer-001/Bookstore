from decimal import Decimal
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from book.models import Book, PromoCode, PromoCodeUsage
from .models import Cart, CartItem, Order, OrderItem
from logs.services import create_audit_log

def get_user_cart(user):
    cart, created = Cart.objects.get_or_create(user=user)
    return cart


@login_required
def add_to_cart(request, book_id):
    book = get_object_or_404(Book, id=book_id)

    if book.stock <= 0:
        messages.error(request, "Этой книги нет в наличии.")
        next_url = request.POST.get("next")
        if next_url:
            return redirect(next_url)
        return redirect("cart_detail")

    cart = get_user_cart(request.user)

    cart_item, created = CartItem.objects.get_or_create(
        cart=cart,
        book=book,
        defaults={"quantity": 1}
    )

    create_audit_log(
        request.user,
        "Добавление в корзину",
        "Книга",
        book.id,
        f"Добавлена книга: {book.title}"
    )

    if not created:
        if cart_item.quantity < book.stock:
            cart_item.quantity += 1
            cart_item.save()
        else:
            messages.error(request, "Нельзя добавить больше книг, чем есть в наличии.")

    next_url = request.POST.get("next")
    if next_url:
        return redirect(next_url)
    return redirect("cart_detail")


@login_required
def cart_detail(request):
    cart = get_user_cart(request.user)
    items = cart.items.select_related("book", "book__category").order_by("created_at")

    cart_items = []
    total_price = Decimal("0.00")

    for item in items:
        item_total = item.total_price()
        total_price += item_total

        cart_items.append({
            "book": item.book,
            "quantity": item.quantity,
            "item_total": item_total,
        })

    total_quantity = cart.total_quantity()

    applied_promo = PromoCodeUsage.objects.filter(user=request.user).select_related("promo_code").first()

    discount_amount = Decimal("0.00")
    final_total_price = total_price

    if applied_promo:
        percent = Decimal(applied_promo.promo_code.percent)
        discount_amount = (total_price * percent / Decimal("100")).quantize(Decimal("0.01"))
        final_total_price = (total_price - discount_amount).quantize(Decimal("0.01"))

    context = {
        "cart": cart,
        "cart_items": cart_items,
        "total_price": total_price,
        "total_quantity": total_quantity,
        "applied_promo": applied_promo,
        "discount_amount": discount_amount,
        "final_total_price": final_total_price,
    }
    return render(request, "order/cart.html", context)


@login_required
def increase_cart_item(request, book_id):
    cart = get_user_cart(request.user)
    cart_item = get_object_or_404(CartItem, cart=cart, book_id=book_id)

    if cart_item.quantity < cart_item.book.stock:
        cart_item.quantity += 1
        cart_item.save()
    else:
        messages.error(request, "Нельзя добавить больше книг, чем есть в наличии.")

    return redirect("cart_detail")


@login_required
def decrease_cart_item(request, book_id):
    cart = get_user_cart(request.user)
    cart_item = get_object_or_404(CartItem, cart=cart, book_id=book_id)

    if cart_item.quantity > 1:
        cart_item.quantity -= 1
        cart_item.save()
    else:
        cart_item.delete()

    return redirect("cart_detail")


@login_required
def remove_from_cart(request, book_id):
    cart = get_user_cart(request.user)
    cart_item = get_object_or_404(CartItem, cart=cart, book_id=book_id)
    cart_item.delete()
    return redirect("cart_detail")


@login_required
def remove_selected_from_cart(request):
    if request.method == "POST":
        selected_items = request.POST.getlist("selected_items")
        cart = get_user_cart(request.user)

        if selected_items:
            CartItem.objects.filter(cart=cart, book_id__in=selected_items).delete()

    return redirect("cart_detail")


@login_required
def clear_cart(request):
    if request.method == "POST":
        cart = get_user_cart(request.user)
        cart.items.all().delete()
    return redirect("cart_detail")


@login_required
def apply_cart_promo_code(request):
    if request.method == "POST":
        code = request.POST.get("promo_code", "").strip()

        promo = PromoCode.objects.filter(code__iexact=code, is_active=True).first()

        if not promo:
            messages.error(request, "Промокод не найден или неактивен.", extra_tags="promo")
            return redirect("cart_detail")

        PromoCodeUsage.objects.update_or_create(
            user=request.user,
            defaults={"promo_code": promo}
        )

        messages.success(
            request,
            f"Промокод {promo.code} успешно применён.",
            extra_tags="promo"
        )

        create_audit_log(
            request.user,
            "Применение промокода",
            "Промокод",
            promo.id,
            f"Применен промокод: {promo.code}"
        )

    return redirect("cart_detail")


@login_required
def remove_cart_promo_code(request):
    if request.method == "POST":
        promo_usage = PromoCodeUsage.objects.filter(user=request.user).select_related("promo_code").first()

        if promo_usage:
            PromoCodeUsage.objects.filter(user=request.user).delete()
            messages.success(request, "Промокод отменён.", extra_tags="promo")
            create_audit_log(
                request.user,
                "Отмена промокода",
                "Промокод",
                promo_usage.promo_code.id,
                f"Отменен промокод: {promo_usage.promo_code.id}"
            )

    return redirect("cart_detail")


@login_required
def checkout_view(request):
    cart = get_user_cart(request.user)
    items = cart.items.select_related("book", "book__category").order_by("created_at")

    if not items.exists():
        return redirect("cart_detail")

    cart_items = []
    total_amount = Decimal("0.00")

    for item in items:
        item_total = item.total_price()
        total_amount += item_total

        cart_items.append({
            "book": item.book,
            "quantity": item.quantity,
            "item_total": item_total,
        })

    total_quantity = cart.total_quantity()

    applied_promo = PromoCodeUsage.objects.filter(user=request.user).select_related("promo_code").first()

    discount_amount = Decimal("0.00")
    final_total_amount = total_amount

    if applied_promo:
        percent = Decimal(applied_promo.promo_code.percent)
        discount_amount = (total_amount * percent / Decimal("100")).quantize(Decimal("0.01"))
        final_total_amount = (total_amount - discount_amount).quantize(Decimal("0.01"))

    stores = [
        "Магазин на проспекте Абая, 25",
        "Магазин на улице Назарбаева, 101",
        "Магазин в ТРЦ Mega",
    ]

    pickup_points = [
        "Пункт выдачи на улице Толе би, 55",
        "Пункт выдачи на улице Сейфуллина, 18",
        "Пункт выдачи в районе Арбата",
    ]

    if request.method == "POST":
        delivery_method = request.POST.get("delivery_method", "")
        pickup_type = request.POST.get("pickup_type", "")
        store_location = request.POST.get("store_location", "")
        point_location = request.POST.get("point_location", "")
        if pickup_type == "store":
            pickup_location = store_location
        elif pickup_type == "point":
            pickup_location = point_location
        else:
            pickup_location = ""
        street_house = request.POST.get("street_house", "").strip()
        apartment = request.POST.get("apartment", "").strip()
        courier_comment = request.POST.get("courier_comment", "").strip()
        payment_method = request.POST.get("payment_method", "")
        full_name = request.POST.get("full_name", "").strip()
        email = request.POST.get("email", "").strip()
        phone = request.POST.get("phone", "").strip()

        if not delivery_method:
            messages.error(request, "Выберите способ получения.")
            return redirect("checkout")

        if delivery_method == "pickup":
            if not pickup_type:
                messages.error(request, "Выберите тип самовывоза.")
                return redirect("checkout")
            if not pickup_location:
                messages.error(request, "Выберите точку получения.")
                return redirect("checkout")

        if delivery_method == "courier":
            if not street_house:
                messages.error(request, "Введите улицу и номер дома.")
                return redirect("checkout")

        if not payment_method:
            messages.error(request, "Выберите способ оплаты.")
            return redirect("checkout")

        if not full_name or not email or not phone:
            messages.error(request, "Заполните ФИО, email и телефон.")
            return redirect("checkout")

        for item in items:
            if item.quantity > item.book.stock:
                messages.error(request, f"Недостаточно товара: {item.book.title}")
                return redirect("cart_detail")

        with transaction.atomic():
            is_paid = payment_method in ["sbp", "card"]
            paid_at = timezone.now() if is_paid else None

            order = Order.objects.create(
                user=request.user,
                status="new",
                total_amount=final_total_amount,
                delivery_method=delivery_method,
                pickup_type=pickup_type if delivery_method == "pickup" else None,
                pickup_location=pickup_location if delivery_method == "pickup" else None,
                street_house=street_house if delivery_method == "courier" else None,
                apartment=apartment if delivery_method == "courier" else None,
                courier_comment=courier_comment if delivery_method == "courier" else None,
                payment_method=payment_method,
                full_name=full_name,
                email=email,
                phone=phone,
                total_quantity=total_quantity,
                discount_amount=discount_amount,
                promo_code=applied_promo.promo_code.code if applied_promo else None,
                is_paid=is_paid,
                paid_at=paid_at,
            )

            for item in items:
                OrderItem.objects.create(
                    order=order,
                    book=item.book,
                    quantity=item.quantity,
                    unit_price=item.book.price,
                )

                item.book.stock -= item.quantity
                if item.book.stock < 0:
                    item.book.stock = 0
                item.book.save()

            if applied_promo and is_paid:
                applied_promo.promo_code.is_active = False
                applied_promo.promo_code.save()

            cart.items.all().delete()
            PromoCodeUsage.objects.filter(user=request.user).delete()

        messages.success(request, "Заказ успешно оформлен.")
        create_audit_log(
            request.user,
            "Оформление заказа",
            "Заказ",
            order.id,
            f"Оформлен заказ на сумму {order.total_amount}"
        )
        return redirect("order_success", order_id=order.id)

    context = {
        "cart_items": cart_items,
        "total_quantity": total_quantity,
        "total_amount": total_amount,
        "discount_amount": discount_amount,
        "final_total_amount": final_total_amount,
        "applied_promo": applied_promo,
        "stores": stores,
        "pickup_points": pickup_points,
        "user_full_name": request.user.full_name,
        "user_email": request.user.email,
    }
    return render(request, "order/checkout.html", context)


@login_required
def order_success_view(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    return render(request, "order/order_success.html", {"order": order})

@login_required
def order_history_view(request):
    orders = (
        Order.objects.filter(user=request.user)
        .prefetch_related("items__book",
                          "items__book__category",
                          "items__book__author")
        .order_by("-created_at")
    )
    return render(request, "order/order_history.html", {"orders": orders})