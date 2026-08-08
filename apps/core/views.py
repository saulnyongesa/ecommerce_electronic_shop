from django.shortcuts import render

from apps.products.models import Category, Product


def home(request):
    return render(request, 'home.html', {
        'categories': Category.objects.all(),
        'featured_products': Product.objects.filter(is_active=True)[:4],
    })
