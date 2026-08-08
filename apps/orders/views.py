from decimal import Decimal

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from apps.orders.cart import get_or_create_cart
from apps.orders.delivery import get_delivery_provider
from apps.orders.emails import send_order_cancellation_email, send_order_confirmation_email
from apps.orders.forms import CheckoutForm, OrderTrackingForm
from apps.orders.models import CANCELLATION_FEE_PERCENT, DELIVERY_FEE, CartItem, Order, OrderItem
from apps.products.models import Product


def cart_detail(request):
    cart = get_or_create_cart(request)
    return render(request, 'orders/cart.html', {'cart': cart})


def add_to_cart(request, product_id):
    product = get_object_or_404(Product, pk=product_id, is_active=True)
    cart = get_or_create_cart(request)
    quantity = int(request.POST.get('quantity', 1))

    item, created = CartItem.objects.get_or_create(cart=cart, product=product, defaults={'quantity': quantity})
    if not created:
        item.quantity += quantity
        item.save()

    messages.success(request, f'Added {product.name} to your cart.')
    return redirect('orders:cart_detail')


def remove_from_cart(request, item_id):
    cart = get_or_create_cart(request)
    CartItem.objects.filter(pk=item_id, cart=cart).delete()
    return redirect('orders:cart_detail')


def checkout(request):
    cart = get_or_create_cart(request)

    if not cart.items.exists():
        messages.error(request, 'Your cart is empty.')
        return redirect('orders:cart_detail')

    if request.method == 'POST':
        form = CheckoutForm(request.POST)
        if form.is_valid():
            subtotal = cart.total()
            total = subtotal + DELIVERY_FEE

            order = Order.objects.create(
                user=request.user if request.user.is_authenticated else None,
                customer_name=form.cleaned_data['customer_name'],
                customer_email=form.cleaned_data['customer_email'],
                customer_phone=form.cleaned_data['customer_phone'],
                shipping_address=form.cleaned_data['shipping_address'],
                subtotal=subtotal,
                delivery_fee=DELIVERY_FEE,
                total=total,
            )

            for item in cart.items.select_related('product'):
                OrderItem.objects.create(
                    order=order,
                    product=item.product,
                    product_name=item.product.name,
                    unit_price=item.product.price,
                    quantity=item.quantity,
                )

            provider = get_delivery_provider()
            order.delivery_provider = provider.name
            order.tracking_number = provider.create_shipment(order)
            order.save()

            cart.items.all().delete()
            send_order_confirmation_email(order)

            return redirect('orders:order_confirmation', order_number=order.order_number)
    else:
        form = CheckoutForm()

    return render(request, 'orders/checkout.html', {'form': form, 'cart': cart})


def order_confirmation(request, order_number):
    order = get_object_or_404(Order, order_number=order_number)
    return render(request, 'orders/receipt.html', {'order': order})


def order_tracking(request):
    order = None
    error = None

    if request.method == 'POST':
        form = OrderTrackingForm(request.POST)
        if form.is_valid():
            try:
                found = Order.objects.get(
                    order_number=form.cleaned_data['order_number'],
                    customer_email__iexact=form.cleaned_data['email'],
                )
                return redirect('orders:order_confirmation', order_number=found.order_number)
            except Order.DoesNotExist:
                error = 'We could not find an order matching that number and email.'
    else:
        form = OrderTrackingForm()

    return render(request, 'orders/tracking.html', {'form': form, 'order': order, 'error': error})


def order_cancel(request, order_number):
    order = get_object_or_404(Order, order_number=order_number)

    if request.method == 'POST':
        email = request.POST.get('email', '')
        if email.lower() != order.customer_email.lower():
            messages.error(request, 'Email does not match this order.')
        elif not order.is_cancellable():
            messages.error(request, f'This order cannot be cancelled (status: {order.get_status_display()}).')
        else:
            fee = (order.total * CANCELLATION_FEE_PERCENT / Decimal('100')).quantize(Decimal('0.01'))
            order.transaction_fee = fee
            order.refund_amount = order.total - fee
            order.status = 'cancelled'
            order.cancelled_at = timezone.now()
            order.save()
            send_order_cancellation_email(order)
            messages.success(request, f'Order cancelled. Refund of {order.refund_amount} will be processed.')

    return redirect('orders:order_confirmation', order_number=order.order_number)
