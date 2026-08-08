from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django import forms

from apps.core.models import SiteSettings


class FirstSuperuserForm(UserCreationForm):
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


class SiteSettingsForm(forms.ModelForm):
    class Meta:
        model = SiteSettings
        fields = (
            'company_name', 'bio', 'tel', 'whatsapp', 'email', 'address',
            'theme', 'logo',
        )
