from django.db.models import Count, Sum

from apps.products.models import Product, ProductView


def _ordered_by_ranking(product_ids, ranking_ids):
    products = Product.objects.filter(pk__in=product_ids).select_related('category').in_bulk()
    return [products[pid] for pid in ranking_ids if pid in products]


def most_purchased_products(limit=10):
    # Import kept local, not module-level: apps.orders.models imports
    # apps.products.models at import time, so a module-level import here
    # would work today but ties the import order together more tightly
    # than this one aggregate query actually needs.
    from apps.orders.models import OrderItem

    ranking = list(
        OrderItem.objects.filter(product__isnull=False)
        .values('product')
        .annotate(total_quantity=Sum('quantity'))
        .order_by('-total_quantity')
        .values_list('product', flat=True)[:limit]
    )
    return _ordered_by_ranking(ranking, ranking)


def most_viewed_products(limit=10):
    ranking = list(
        ProductView.objects.values('product')
        .annotate(view_count=Count('id'))
        .order_by('-view_count')
        .values_list('product', flat=True)[:limit]
    )
    return _ordered_by_ranking(ranking, ranking)
