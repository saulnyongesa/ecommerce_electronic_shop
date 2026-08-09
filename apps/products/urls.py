from django.urls import path

from apps.products import views

app_name = 'products'

urlpatterns = [
    path('categories/', views.category_list, name='category_list'),
    path('categories/<slug:slug>/', views.category_detail, name='category_detail'),
    path('most-viewed/', views.most_viewed, name='most_viewed'),
    path('best-sellers/', views.best_sellers, name='best_sellers'),
    path('products/<slug:slug>/', views.product_detail, name='product_detail'),
]
