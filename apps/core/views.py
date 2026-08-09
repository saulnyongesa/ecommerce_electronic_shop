from datetime import timedelta

from django.shortcuts import render
from django.utils import timezone

from apps.core.models import Promotion
from apps.products.models import Category, Product

NEW_PRODUCT_WINDOW = timedelta(days=14)


def home(request):
    promotion = Promotion.current()
    return render(request, 'home.html', {
        'categories': Category.objects.all(),
        'featured_products': Product.objects.filter(is_active=True)[:8],
        'new_product_cutoff': timezone.now() - NEW_PRODUCT_WINDOW,
        'promotion': promotion,
        'promo_deadline': promotion.end_at.isoformat() if promotion and promotion.end_at else None,
    })
