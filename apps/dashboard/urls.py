from django.urls import path

from apps.dashboard import views

app_name = 'dashboard'

urlpatterns = [
    path('setup/', views.SetupSuperuserView.as_view(), name='setup'),
    path('login/', views.DashboardLoginView.as_view(), name='login'),
    path('logout/', views.DashboardLogoutView.as_view(), name='logout'),
    path('', views.DashboardHomeView.as_view(), name='home'),
    path('branding/', views.BrandingEditView.as_view(), name='branding'),
    path('settings/', views.SettingsView.as_view(), name='settings'),
    path('settings/payments/', views.SettingsPaymentsView.as_view(), name='settings_payments'),
    path('settings/appearance/', views.SettingsAppearanceView.as_view(), name='settings_appearance'),
    path('orders/', views.OrderListView.as_view(), name='order_list'),
    path('orders/<uuid:pk>/', views.OrderDetailView.as_view(), name='order_detail'),
    path('orders/<uuid:pk>/delivery-fee/', views.OrderSetDeliveryFeeView.as_view(), name='order_set_delivery_fee'),
    path('categories/', views.CategoryListView.as_view(), name='category_list'),
    path('categories/new/', views.CategoryCreateView.as_view(), name='category_create'),
    path('categories/<int:pk>/edit/', views.CategoryEditView.as_view(), name='category_edit'),
    path('categories/<int:pk>/delete/', views.CategoryDeleteView.as_view(), name='category_delete'),
    path('categories/<int:pk>/delete/blocked/', views.CategoryDeleteBlockedView.as_view(), name='category_delete_blocked'),
    path(
        'categories/<int:pk>/items/<uuid:product_pk>/reassign/',
        views.CategoryReassignProductView.as_view(),
        name='category_reassign_product',
    ),
    path(
        'categories/<int:pk>/items/<uuid:product_pk>/unpublish/',
        views.CategoryUnpublishProductView.as_view(),
        name='category_unpublish_product',
    ),
    path('products/', views.ProductListView.as_view(), name='product_list'),
    path('products/new/', views.ProductCreateView.as_view(), name='product_create'),
    path('products/<uuid:pk>/edit/', views.ProductEditView.as_view(), name='product_edit'),
    path('products/<uuid:pk>/delete/', views.ProductDeleteView.as_view(), name='product_delete'),
    path('live-stats/', views.LiveStatsView.as_view(), name='live_stats'),
    path('analytics-data/', views.AnalyticsDataView.as_view(), name='analytics_data'),
    path('promotions/', views.PromotionListView.as_view(), name='promotion_list'),
    path('promotions/new/', views.PromotionCreateView.as_view(), name='promotion_create'),
    path('promotions/<int:pk>/edit/', views.PromotionEditView.as_view(), name='promotion_edit'),
    path('promotions/<int:pk>/delete/', views.PromotionDeleteView.as_view(), name='promotion_delete'),
    path('users/', views.UserListView.as_view(), name='user_list'),
    path('users/new/', views.UserCreateView.as_view(), name='user_create'),
    path('users/<int:pk>/edit/', views.UserEditView.as_view(), name='user_edit'),
    path('users/<int:pk>/deactivate/', views.UserDeactivateView.as_view(), name='user_deactivate'),
    path('delivery-locations/', views.DeliveryLocationListView.as_view(), name='delivery_location_list'),
    path('delivery-locations/new/', views.DeliveryLocationCreateView.as_view(), name='delivery_location_create'),
    path(
        'delivery-locations/<int:pk>/edit/',
        views.DeliveryLocationEditView.as_view(),
        name='delivery_location_edit',
    ),
    path(
        'delivery-locations/<int:pk>/delete/',
        views.DeliveryLocationDeleteView.as_view(),
        name='delivery_location_delete',
    ),
]
