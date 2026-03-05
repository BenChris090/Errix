from .models import Cart

def cart_count(request):
    """
    Adds the cart count to the template context for logged-in users.
    """
    count = 0
    if request.user.is_authenticated:
        try:
            cart = Cart.objects.get(user=request.user)
            count = cart.total_items
        except Cart.DoesNotExist:
            count = 0
    return {'cart_count': count}
