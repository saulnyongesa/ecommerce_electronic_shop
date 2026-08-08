from datetime import timedelta

from django.shortcuts import render
from django.utils import timezone

from apps.products.models import Category, Product

NEW_PRODUCT_WINDOW = timedelta(days=14)
PROMO_DURATION = timedelta(days=3)


def home(request):
    return render(request, 'home.html', {
        'categories': Category.objects.all(),
        'featured_products': Product.objects.filter(is_active=True)[:8],
        'new_product_cutoff': timezone.now() - NEW_PRODUCT_WINDOW,
        'promo_deadline': (timezone.now() + PROMO_DURATION).isoformat(),
    })
