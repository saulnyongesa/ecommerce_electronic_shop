from apps.core.emails import send_templated_email
from apps.core.models import SiteSettings


def send_order_confirmation_email(order):
    send_templated_email(
        order.customer_email,
        f'Order Confirmation - {order.order_number}',
        'emails/order_confirmation',
        {'order': order, 'site_settings': SiteSettings.load()},
    )


def send_order_status_update_email(order):
    send_templated_email(
        order.customer_email,
        f'Order {order.order_number} - {order.get_status_display()}',
        'emails/order_status_update',
        {'order': order, 'site_settings': SiteSettings.load()},
    )


def send_order_cancellation_email(order):
    send_templated_email(
        order.customer_email,
        f'Order {order.order_number} Cancelled',
        'emails/order_cancellation',
        {'order': order, 'site_settings': SiteSettings.load()},
    )
