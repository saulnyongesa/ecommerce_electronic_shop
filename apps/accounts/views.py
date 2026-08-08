from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import redirect, render
from django.urls import reverse, reverse_lazy
from django.utils.decorators import method_decorator
from django.views import View

from apps.accounts.forms import ProfileForm, RegistrationForm, StyledAuthenticationForm
from apps.accounts.models import Profile
from apps.orders.cart import merge_session_cart_into_user_cart
from apps.orders.models import Order


class RegisterView(View):
    def get(self, request):
        return render(request, 'accounts/register.html', {'form': RegistrationForm()})

    def post(self, request):
        form = RegistrationForm(request.POST)
        if form.is_valid():
            pre_login_session_key = request.session.session_key
            user = form.save()
            Profile.objects.create(user=user)
            login(request, user)
            merge_session_cart_into_user_cart(request, user, session_key=pre_login_session_key)
            return redirect('accounts:profile')
        return render(request, 'accounts/register.html', {'form': form})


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
        return reverse('accounts:profile')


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
