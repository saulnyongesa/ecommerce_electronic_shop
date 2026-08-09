from django.core.cache import cache
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, render

from apps.products.models import Category, Product
from apps.products.tracking import record_product_view

CATEGORY_PAGE_SIZE = 24
PRODUCT_DETAIL_CACHE_TTL = 300  # seconds
PRODUCT_DETAIL_CACHE_KEY = 'product_detail:{slug}'


def category_list(request):
    categories = Category.objects.all()
    return render(request, 'products/category_list.html', {'categories': categories})


def category_detail(request, slug):
    category = get_object_or_404(Category, slug=slug)
    products_qs = category.products.filter(is_active=True)

    paginator = Paginator(products_qs, CATEGORY_PAGE_SIZE)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'products/category_detail.html', {
        'category': category,
        'products': page_obj,
        'page_obj': page_obj,
    })


def invalidate_product_cache(product):
    """Called from the dashboard's product edit/delete views -- busts the
    cache the moment a write happens, rather than only relying on the TTL
    (which would otherwise let a stale product detail page linger for up
    to PRODUCT_DETAIL_CACHE_TTL seconds after an edit)."""
    cache.delete(PRODUCT_DETAIL_CACHE_KEY.format(slug=product.slug))


def product_detail(request, slug):
    cache_key = PRODUCT_DETAIL_CACHE_KEY.format(slug=slug)
    product = cache.get(cache_key)
    if product is None:
        product = get_object_or_404(Product, slug=slug, is_active=True)
        cache.set(cache_key, product, PRODUCT_DETAIL_CACHE_TTL)

    record_product_view(request, product)

    return render(request, 'products/product_detail.html', {'product': product})
