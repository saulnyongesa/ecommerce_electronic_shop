from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('api/', include('api.urls')),
    path('dashboard/', include('apps.dashboard.urls')),
    path('shop/', include('apps.products.urls')),
    path('account/', include('apps.accounts.urls')),
    # CKEditor 5's widget template references this URL name unconditionally
    # (even with no image-upload toolbar button configured), so it must
    # always resolve. django_ckeditor_5 gates the view itself behind
    # CKEDITOR_5_FILE_UPLOAD_PERMISSION (defaults to "staff"), matching the
    # trust model already used for who can write product descriptions.
    path('ckeditor5/', include('django_ckeditor_5.urls')),
    path('', include('apps.orders.urls')),
    path('', include('apps.core.urls')),
]

if settings.DEBUG:
    urlpatterns += [path('admin/', admin.site.urls)]
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    if 'debug_toolbar' in settings.INSTALLED_APPS:
        urlpatterns += [path('__debug__/', include('debug_toolbar.urls'))]
