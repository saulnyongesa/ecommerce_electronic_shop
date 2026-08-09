from django.urls import path

from apps.orders import views

app_name = 'orders'

urlpatterns = [
    path('cart/', views.cart_detail, name='cart_detail'),
    path('cart/add/<uuid:product_id>/', views.add_to_cart, name='add_to_cart'),
    path('cart/remove/<int:item_id>/', views.remove_from_cart, name='remove_from_cart'),
    path('checkout/', views.checkout, name='checkout'),
    path('orders/mpesa/callback/', views.mpesa_callback, name='mpesa_callback'),
    path('orders/track/', views.order_tracking, name='order_tracking'),
    path('orders/<str:order_number>/payment-pending/', views.payment_pending, name='payment_pending'),
    path('orders/<str:order_number>/payment-status/', views.payment_status, name='payment_status'),
    path('orders/<str:order_number>/', views.order_confirmation, name='order_confirmation'),
    path('orders/<str:order_number>/cancel/', views.order_cancel, name='order_cancel'),
]
