from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django_ckeditor_5.widgets import CKEditor5Widget

from apps.core.forms import BootstrapFormMixin, BootstrapModelForm
from apps.core.models import SiteSettings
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
