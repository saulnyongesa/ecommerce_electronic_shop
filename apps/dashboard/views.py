from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import login
from django.contrib.auth.models import User
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import redirect, render
from django.urls import reverse, reverse_lazy
from django.utils.decorators import method_decorator
from django.views import View

from apps.core.models import SiteSettings
from apps.dashboard.forms import FirstSuperuserForm, SiteSettingsForm
from apps.products.models import Category, Product


class SetupSuperuserView(View):
    def dispatch(self, request, *args, **kwargs):
        if User.objects.filter(is_superuser=True).exists():
            return redirect('dashboard:login')
        return super().dispatch(request, *args, **kwargs)

    def get(self, request):
        return render(request, 'dashboard/setup.html', {'form': FirstSuperuserForm()})

    def post(self, request):
        form = FirstSuperuserForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('dashboard:home')
        return render(request, 'dashboard/setup.html', {'form': form})


class DashboardLoginView(LoginView):
    template_name = 'dashboard/login.html'
    redirect_authenticated_user = True

    def get_success_url(self):
        return reverse('dashboard:home')


class DashboardLogoutView(LogoutView):
    next_page = reverse_lazy('dashboard:login')


@method_decorator(staff_member_required(login_url=reverse_lazy('dashboard:login')), name='dispatch')
class DashboardHomeView(View):
    def get(self, request):
        return render(request, 'dashboard/home.html', {
            'site_settings': SiteSettings.load(),
            'product_count': Product.objects.count(),
            'category_count': Category.objects.count(),
        })


@method_decorator(staff_member_required(login_url=reverse_lazy('dashboard:login')), name='dispatch')
class BrandingEditView(View):
    def get(self, request):
        form = SiteSettingsForm(instance=SiteSettings.load())
        return render(request, 'dashboard/branding_form.html', {'form': form})

    def post(self, request):
        instance = SiteSettings.load()
        form = SiteSettingsForm(request.POST, request.FILES, instance=instance)
        if form.is_valid():
            form.save()
            return render(request, 'dashboard/_form_success.html')
        return render(request, 'dashboard/branding_form.html', {'form': form})
