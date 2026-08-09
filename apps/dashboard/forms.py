from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django_ckeditor_5.widgets import CKEditor5Widget

from apps.core.forms import BootstrapFormMixin, BootstrapModelForm
from apps.core.models import Promotion, SiteSettings
from apps.products.models import Category, Product


class FirstSuperuserForm(BootstrapFormMixin, UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'email')

    def save(self, commit=True):
        user = super().save(commit=False)
        user.is_staff = True
        user.is_superuser = True
        if commit:
            user.save()
        return user


class SiteSettingsForm(BootstrapModelForm):
    class Meta:
        model = SiteSettings
        fields = (
            'company_name', 'bio', 'tel', 'whatsapp', 'email', 'address',
            'theme', 'logo', 'mpesa_enabled',
        )


class SiteSettingsGeneralForm(BootstrapModelForm):
    class Meta:
        model = SiteSettings
        fields = ('company_name', 'bio', 'tel', 'whatsapp', 'email', 'address', 'theme', 'logo')


class SiteSettingsPaymentsForm(BootstrapModelForm):
    class Meta:
        model = SiteSettings
        fields = ('mpesa_enabled',)


COLOR_INPUT_ATTRS = {'type': 'color', 'class': 'form-control form-control-color'}


class SiteSettingsAppearanceForm(BootstrapModelForm):
    class Meta:
        model = SiteSettings
        fields = ('menu_color', 'footer_color', 'button_color')
        widgets = {
            'menu_color': forms.TextInput(attrs=COLOR_INPUT_ATTRS),
            'footer_color': forms.TextInput(attrs=COLOR_INPUT_ATTRS),
            'button_color': forms.TextInput(attrs=COLOR_INPUT_ATTRS),
        }


class ProductForm(BootstrapModelForm):
    class Meta:
        model = Product
        fields = ['name', 'category', 'description', 'price', 'stock_quantity', 'image', 'is_active']
        widgets = {
            'description': CKEditor5Widget(config_name='default'),
        }


class CategoryForm(BootstrapModelForm):
    class Meta:
        model = Category
        fields = ['name', 'icon']


class PromotionForm(BootstrapModelForm):
    class Meta:
        model = Promotion
        fields = ['title', 'description', 'image', 'link_url', 'is_active', 'start_at', 'end_at']
        widgets = {
            'start_at': forms.DateTimeInput(attrs={'type': 'datetime-local'}, format='%Y-%m-%dT%H:%M'),
            'end_at': forms.DateTimeInput(attrs={'type': 'datetime-local'}, format='%Y-%m-%dT%H:%M'),
        }
