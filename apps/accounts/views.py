from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import redirect, render
from django.urls import reverse, reverse_lazy
from django.utils.decorators import method_decorator
from django.utils.http import url_has_allowed_host_and_scheme
from django.views import View

from apps.accounts.forms import ProfileForm, RegistrationForm, StyledAuthenticationForm
from apps.accounts.models import Profile
from apps.orders.cart import merge_session_cart_into_user_cart
from apps.orders.models import Order


def _validated_next_url(request):
    next_url = request.POST.get('next') or request.GET.get('next')
    if next_url and url_has_allowed_host_and_scheme(
        next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure(),
    ):
        return next_url
    return None


class RegisterView(View):
    def get(self, request):
        return render(request, 'accounts/register.html', {
            'form': RegistrationForm(), 'next': request.GET.get('next', ''),
        })

    def post(self, request):
        form = RegistrationForm(request.POST)
        if form.is_valid():
            pre_login_session_key = request.session.session_key
            user = form.save()
            Profile.objects.create(user=user)
            login(request, user)
            merge_session_cart_into_user_cart(request, user, session_key=pre_login_session_key)
            return redirect(_validated_next_url(request) or 'accounts:profile')
        return render(request, 'accounts/register.html', {
            'form': form, 'next': request.POST.get('next', ''),
        })


class AccountLoginView(LoginView):
    template_name = 'accounts/login.html'
    redirect_authenticated_user = True
    authentication_form = StyledAuthenticationForm

    def form_valid(self, form):
        pre_login_session_key = self.request.session.session_key
        response = super().form_valid(form)
        merge_session_cart_into_user_cart(self.request, self.request.user, session_key=pre_login_session_key)
        return response

    def get_success_url(self):
        # Honor the standard ?next= redirect-target convention (e.g. the
        # checkout page's "Log in" prompt sends customers back to their
        # cart) before falling back to the profile page -- this was
        # previously hardcoded to always ignore `next`.
        redirect_to = self.get_redirect_url()
        return redirect_to or reverse('accounts:profile')


class AccountLogoutView(LogoutView):
    next_page = reverse_lazy('home')


@method_decorator(login_required(login_url=reverse_lazy('accounts:login')), name='dispatch')
class ProfileView(View):
    def get(self, request):
        profile, _ = Profile.objects.get_or_create(user=request.user)
        form = ProfileForm(initial={
            'first_name': request.user.first_name,
            'last_name': request.user.last_name,
            'phone': profile.phone,
            'address': profile.address,
        })
        return render(request, 'accounts/profile.html', {
            'form': form,
            'profile': profile,
            'orders': Order.objects.filter(user=request.user),
        })

    def post(self, request):
        profile, _ = Profile.objects.get_or_create(user=request.user)
        form = ProfileForm(request.POST)
        if form.is_valid():
            request.user.first_name = form.cleaned_data['first_name']
            request.user.last_name = form.cleaned_data['last_name']
            request.user.save()
            profile.phone = form.cleaned_data['phone']
            profile.address = form.cleaned_data['address']
            profile.save()
            return redirect('accounts:profile')
        return render(request, 'accounts/profile.html', {
            'form': form,
            'profile': profile,
            'orders': Order.objects.filter(user=request.user),
        })
