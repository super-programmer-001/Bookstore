from .models import Cart

# для отображения числа в корзине на всех страницах
def cart_total_quantity(request):
    if request.user.is_authenticated:
        try:
            cart = Cart.objects.get(user=request.user)
            total_quantity = cart.total_quantity()
        except Cart.DoesNotExist:
            total_quantity = 0
    else:
        total_quantity = 0

    return {
        "cart_total_quantity": total_quantity
    }