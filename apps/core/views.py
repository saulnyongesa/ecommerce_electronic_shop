from django.shortcuts import render

CATEGORIES = [
    {'name': 'Phones', 'icon': 'bi-phone'},
    {'name': 'Computers', 'icon': 'bi-laptop'},
    {'name': 'Spare Parts', 'icon': 'bi-cpu'},
    {'name': 'Accessories', 'icon': 'bi-earbuds'},
]

FEATURED_PRODUCTS = [
    {'name': 'Sample Smartphone', 'price': '499.00'},
    {'name': 'Sample Laptop', 'price': '899.00'},
    {'name': 'Sample Headphones', 'price': '79.00'},
    {'name': 'Sample Charger', 'price': '19.00'},
]


def home(request):
    return render(request, 'home.html', {
        'categories': CATEGORIES,
        'featured_products': FEATURED_PRODUCTS,
    })
