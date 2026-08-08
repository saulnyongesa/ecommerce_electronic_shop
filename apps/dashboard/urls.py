from django.urls import path

from apps.dashboard import views

app_name = 'dashboard'

urlpatterns = [
    path('setup/', views.SetupSuperuserView.as_view(), name='setup'),
    path('login/', views.DashboardLoginView.as_view(), name='login'),
    path('logout/', views.DashboardLogoutView.as_view(), name='logout'),
    path('', views.DashboardHomeView.as_view(), name='home'),
    path('branding/', views.BrandingEditView.as_view(), name='branding'),
    path('orders/', views.OrderListView.as_view(), name='order_list'),
    path('orders/<uuid:pk>/', views.OrderDetailView.as_view(), name='order_detail'),
]
