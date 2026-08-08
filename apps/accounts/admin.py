from django.contrib import admin

from apps.accounts.models import Profile


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'phone', 'two_fa_enabled', 'created_at')
    search_fields = ('user__username', 'user__email', 'phone')
