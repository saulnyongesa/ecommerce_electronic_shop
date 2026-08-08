from django.contrib import admin

from apps.orders.models import Cart, CartItem, Order, OrderItem


class CartItemInline(admin.TabularInline):
    model = CartItem
    extra = 0


@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'session_key', 'created_at')
    inlines = [CartItemInline]


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ('product_name', 'unit_price', 'quantity', 'line_total')
    can_delete = False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('order_number', 'customer_name', 'status', 'total', 'created_at')
    list_filter = ('status',)
    search_fields = ('order_number', 'customer_name', 'customer_email')
    readonly_fields = (
        'id', 'order_number', 'subtotal', 'delivery_fee', 'total',
        'transaction_fee', 'refund_amount', 'created_at', 'updated_at',
    )
    inlines = [OrderItemInline]
