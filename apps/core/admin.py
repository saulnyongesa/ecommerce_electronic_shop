from django.contrib import admin

from apps.core.models import SiteSettings


@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    readonly_fields = ('favicon', 'logo_webp')
    fields = (
        'company_name',
        'bio',
        'tel',
        'whatsapp',
        'email',
        'address',
        'theme',
        'logo',
        'favicon',
        'logo_webp',
    )

    def has_add_permission(self, request):
        return not SiteSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False
