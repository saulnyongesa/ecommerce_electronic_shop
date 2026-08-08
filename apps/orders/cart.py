from apps.orders.models import Cart, CartItem


def get_or_create_cart(request):
    if request.user.is_authenticated:
        cart, _ = Cart.objects.get_or_create(user=request.user)
        return cart

    if not request.session.session_key:
        request.session.save()
    session_key = request.session.session_key

    cart, _ = Cart.objects.get_or_create(user=None, session_key=session_key)
    return cart


def merge_session_cart_into_user_cart(request, user, session_key=None):
    # django.contrib.auth.login() rotates the session key (session-fixation
    # protection), so by the time this runs post-login, request.session's
    # *current* key is already a different one from the anonymous cart's --
    # callers that merge around a login() call must capture and pass the
    # pre-login session_key explicitly rather than relying on the default.
    session_key = session_key or request.session.session_key
    if not session_key:
        return

    anon_cart = Cart.objects.filter(user=None, session_key=session_key).first()
    if not anon_cart or not anon_cart.items.exists():
        return

    user_cart, _ = Cart.objects.get_or_create(user=user)

    for item in anon_cart.items.select_related('product'):
        existing = CartItem.objects.filter(cart=user_cart, product=item.product).first()
        if existing:
            existing.quantity += item.quantity
            existing.save()
        else:
            CartItem.objects.create(cart=user_cart, product=item.product, quantity=item.quantity)

    anon_cart.delete()
