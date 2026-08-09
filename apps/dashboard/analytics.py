from datetime import timedelta

from django.db.models import Count, Sum
from django.db.models.functions import TruncDay, TruncMonth, TruncWeek
from django.utils import timezone

from apps.orders.models import ORDER_STATUS_CHOICES, Order
from apps.products.models import ProductView

# TruncDay (not TruncDate) -- TruncDate assumes a DateTimeField input and
# breaks on sqlite when annotating ProductView.viewed_on, which is a plain
# DateField. TruncDay/TruncWeek/TruncMonth all handle DateField and
# DateTimeField input correctly.
TRUNC_FUNCS = {'daily': TruncDay, 'weekly': TruncWeek, 'monthly': TruncMonth}
# How far back each period looks -- enough buckets to make a chart worth
# looking at (roughly two weeks of days, twelve weeks, twelve months)
# without scanning the whole orders table on every dashboard load.
WINDOW_DAYS = {'daily': 14, 'weekly': 84, 'monthly': 365}
STATUS_LABELS = dict(ORDER_STATUS_CHOICES)


def _trunc_func(period):
    return TRUNC_FUNCS.get(period, TruncDay)


def _window_start(period):
    return timezone.now() - timedelta(days=WINDOW_DAYS.get(period, WINDOW_DAYS['daily']))


def sales_over_time(period='daily'):
    trunc = _trunc_func(period)
    rows = (
        Order.objects.filter(created_at__gte=_window_start(period))
        .annotate(bucket=trunc('created_at'))
        .values('bucket')
        .annotate(total=Sum('total'))
        .order_by('bucket')
    )
    return {
        'labels': [row['bucket'].strftime('%Y-%m-%d') for row in rows],
        'values': [float(row['total'] or 0) for row in rows],
    }


def orders_by_status(period='daily'):
    rows = (
        Order.objects.filter(created_at__gte=_window_start(period))
        .values('status')
        .annotate(count=Count('id'))
        .order_by('-count')
    )
    return {
        'labels': [STATUS_LABELS.get(row['status'], row['status']) for row in rows],
        'values': [row['count'] for row in rows],
    }


def activity_over_time(period='daily'):
    trunc = _trunc_func(period)
    since = _window_start(period).date()
    rows = (
        ProductView.objects.filter(viewed_on__gte=since)
        .annotate(bucket=trunc('viewed_on'))
        .values('bucket')
        .annotate(count=Count('id'))
        .order_by('bucket')
    )
    return {
        'labels': [row['bucket'].strftime('%Y-%m-%d') for row in rows],
        'values': [row['count'] for row in rows],
    }


def dashboard_analytics(period='daily'):
    if period not in TRUNC_FUNCS:
        period = 'daily'
    return {
        'period': period,
        'sales_over_time': sales_over_time(period),
        'orders_by_status': orders_by_status(period),
        'activity_over_time': activity_over_time(period),
    }
