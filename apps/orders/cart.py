from apps.orders.models import Cart


def get_or_create_cart(request):
    if request.user.is_authenticated:
        cart, _ = Cart.objects.get_or_create(user=request.user)
        return cart

    if not request.session.session_key:
        request.session.save()
    session_key = request.session.session_key

    cart, _ = Cart.objects.get_or_create(user=None, session_key=session_key)
    return cart
