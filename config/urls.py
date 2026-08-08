from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('api/', include('api.urls')),
    path('dashboard/', include('apps.dashboard.urls')),
    path('shop/', include('apps.products.urls')),
    path('account/', include('apps.accounts.urls')),
    path('', include('apps.orders.urls')),
    path('', include('apps.core.urls')),
]

if settings.DEBUG:
    urlpatterns += [path('admin/', admin.site.urls)]
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    if 'debug_toolbar' in settings.INSTALLED_APPS:
        urlpatterns += [path('__debug__/', include('debug_toolbar.urls'))]
