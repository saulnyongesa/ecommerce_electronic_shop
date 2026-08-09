import json
import logging
from decimal import Decimal

from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from apps.core.models import SiteSettings
from apps.orders.cart import get_or_create_cart
from apps.orders.delivery import get_delivery_provider
from apps.orders.emails import send_order_cancellation_email, send_order_confirmation_email
from apps.orders.forms import CheckoutForm, OrderTrackingForm
from apps.orders.models import CANCELLATION_FEE_PERCENT, CartItem, Order, OrderItem
from apps.orders.mpesa import MpesaClient, normalize_phone_number
from apps.products.models import Product

logger = logging.getLogger(__name__)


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

    mpesa_client = MpesaClient()
    mpesa_available = SiteSettings.load().mpesa_enabled and mpesa_client.is_configured()

    if request.method == 'POST':
        form = CheckoutForm(request.POST, mpesa_available=mpesa_available)
        if form.is_valid():
            subtotal = cart.total()
            delivery_location = form.cleaned_data['delivery_location']
            delivery_fee = delivery_location.fee if delivery_location else Decimal('0.00')
            total = subtotal + delivery_fee
            payment_method = form.cleaned_data['payment_method']
            if payment_method == 'mpesa' and not mpesa_available:
                payment_method = 'cash_on_delivery'

            order = Order.objects.create(
                user=request.user if request.user.is_authenticated else None,
                customer_name=form.cleaned_data['customer_name'],
                customer_email=form.cleaned_data['customer_email'],
                customer_phone=form.cleaned_data['customer_phone'],
                shipping_address=form.cleaned_data['shipping_address'],
                subtotal=subtotal,
                delivery_location=delivery_location,
                delivery_fee=delivery_fee,
                delivery_fee_pending=delivery_location is None,
                total=total,
                payment_method=payment_method,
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

            if payment_method == 'mpesa' and mpesa_available:
                try:
                    response = mpesa_client.stk_push(
                        phone_number=normalize_phone_number(order.customer_phone),
                        amount=order.total,
                        account_reference=order.order_number,
                        transaction_desc=f'Payment for order {order.order_number}',
                    )
                    order.mpesa_checkout_request_id = response.get('CheckoutRequestID', '')
                    order.save()
                    cart.items.all().delete()
                    return redirect('orders:payment_pending', order_number=order.order_number)
                except Exception:
                    logger.exception('M-Pesa STK push failed for order %s', order.order_number)
                    order.payment_status = 'failed'
                    order.save()
                    cart.items.all().delete()
                    send_order_confirmation_email(order)
                    messages.error(
                        request,
                        'We could not start the M-Pesa payment. Your order was saved -- '
                        'please contact support to arrange payment.',
                    )
                    return redirect('orders:order_confirmation', order_number=order.order_number)

            order.save()
            cart.items.all().delete()
            send_order_confirmation_email(order)
            return redirect('orders:order_confirmation', order_number=order.order_number)
    else:
        form = CheckoutForm(mpesa_available=mpesa_available)

    return render(request, 'orders/checkout.html', {
        'form': form, 'cart': cart, 'mpesa_available': mpesa_available,
    })


def payment_pending(request, order_number):
    order = get_object_or_404(Order, order_number=order_number)
    return render(request, 'orders/payment_pending.html', {'order': order})


def payment_status(request, order_number):
    order = get_object_or_404(Order, order_number=order_number)
    return JsonResponse({'payment_status': order.payment_status})


@csrf_exempt
@require_POST
def mpesa_callback(request):
    # Safaricom's Daraja API cannot supply a Django CSRF token, and this
    # view only ever mutates the one order matched by CheckoutRequestID --
    # it has no broader privilege than "mark this specific payment
    # attempt's result," so CSRF exemption here doesn't open anything up.
    try:
        payload = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({'ResultCode': 1, 'ResultDesc': 'Invalid payload'}, status=400)

    result = MpesaClient.parse_callback(payload)
    checkout_request_id = result.get('checkout_request_id')

    order = Order.objects.filter(mpesa_checkout_request_id=checkout_request_id).first()
    if order is None:
        logger.warning('M-Pesa callback for unknown CheckoutRequestID: %s', checkout_request_id)
    else:
        order.payment_status = 'paid' if result['success'] else 'failed'
        if result.get('receipt_number'):
            order.mpesa_receipt_number = result['receipt_number']
        order.save()
        if order.payment_status == 'paid':
            send_order_confirmation_email(order)

    # Daraja expects this exact acknowledgement shape regardless of what we
    # did with the payload -- it retries the callback if it doesn't get one.
    return JsonResponse({'ResultCode': 0, 'ResultDesc': 'Confirmation Received Successfully'})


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
