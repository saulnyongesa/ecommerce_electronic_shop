from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import login
from django.contrib.auth.models import User
from django.contrib.auth.views import LoginView, LogoutView
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils.decorators import method_decorator
from django.views import View

from apps.accounts.forms import StyledAuthenticationForm
from apps.core.models import Promotion, SiteSettings
from apps.dashboard.analytics import dashboard_analytics
from apps.dashboard.forms import (
    CategoryForm,
    DashboardUserCreateForm,
    DashboardUserEditForm,
    DeliveryLocationForm,
    FirstSuperuserForm,
    ProductForm,
    ProductImageFormSet,
    PromotionForm,
    SiteSettingsAppearanceForm,
    SiteSettingsForm,
    SiteSettingsGeneralForm,
    SiteSettingsPaymentsForm,
)
from apps.dashboard.live_stats import compute_stats, get_cached_stats
from apps.orders.emails import send_order_status_update_email
from apps.orders.models import ORDER_STATUS_CHOICES, DeliveryLocation, Order
from apps.orders.mpesa import MpesaClient
from apps.products.models import Category, Product
from apps.products.views import invalidate_product_cache

DASHBOARD_PAGE_SIZE = 25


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
    authentication_form = StyledAuthenticationForm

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
            'order_count': Order.objects.count(),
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


@method_decorator(staff_member_required(login_url=reverse_lazy('dashboard:login')), name='dispatch')
class SettingsView(View):
    """The 'General' page of the settings submenu -- keeps the historical
    'dashboard:settings' URL name/path so existing links and tests still
    resolve, while apps.dashboard.forms.SiteSettingsGeneralForm narrows the
    fields to company/contact/branding only. Payments and Appearance moved
    to their own sub-pages (SettingsPaymentsView, SettingsAppearanceView).
    """

    def get(self, request):
        form = SiteSettingsGeneralForm(instance=SiteSettings.load())
        return render(request, 'dashboard/settings_general.html', {'form': form})

    def post(self, request):
        instance = SiteSettings.load()
        form = SiteSettingsGeneralForm(request.POST, request.FILES, instance=instance)
        if form.is_valid():
            form.save()
            messages.success(request, 'Settings saved.')
            return redirect('dashboard:settings')
        return render(request, 'dashboard/settings_general.html', {'form': form})


@method_decorator(staff_member_required(login_url=reverse_lazy('dashboard:login')), name='dispatch')
class SettingsPaymentsView(View):
    def get(self, request):
        form = SiteSettingsPaymentsForm(instance=SiteSettings.load())
        return render(request, 'dashboard/settings_payments.html', {
            'form': form, 'mpesa_configured': MpesaClient().is_configured(),
        })

    def post(self, request):
        instance = SiteSettings.load()
        form = SiteSettingsPaymentsForm(request.POST, instance=instance)
        if form.is_valid():
            form.save()
            messages.success(request, 'Settings saved.')
            return redirect('dashboard:settings_payments')
        return render(request, 'dashboard/settings_payments.html', {
            'form': form, 'mpesa_configured': MpesaClient().is_configured(),
        })


@method_decorator(staff_member_required(login_url=reverse_lazy('dashboard:login')), name='dispatch')
class SettingsAppearanceView(View):
    def get(self, request):
        form = SiteSettingsAppearanceForm(instance=SiteSettings.load())
        return render(request, 'dashboard/settings_appearance.html', {'form': form})

    def post(self, request):
        instance = SiteSettings.load()
        form = SiteSettingsAppearanceForm(request.POST, instance=instance)
        if form.is_valid():
            form.save()
            messages.success(request, 'Settings saved.')
            return redirect('dashboard:settings_appearance')
        return render(request, 'dashboard/settings_appearance.html', {'form': form})


@method_decorator(staff_member_required(login_url=reverse_lazy('dashboard:login')), name='dispatch')
class OrderListView(View):
    def get(self, request):
        orders_qs = Order.objects.all()

        status = request.GET.get('status', '')
        if status:
            orders_qs = orders_qs.filter(status=status)

        paginator = Paginator(orders_qs, DASHBOARD_PAGE_SIZE)
        page_obj = paginator.get_page(request.GET.get('page'))
        return render(request, 'dashboard/order_list.html', {
            'orders': page_obj, 'page_obj': page_obj,
            'status_choices': ORDER_STATUS_CHOICES, 'selected_status': status,
        })


@method_decorator(staff_member_required(login_url=reverse_lazy('dashboard:login')), name='dispatch')
class OrderDetailView(View):
    def get(self, request, pk):
        order = get_object_or_404(Order, pk=pk)
        return render(request, 'dashboard/order_detail.html', {
            'order': order,
            'status_choices': ORDER_STATUS_CHOICES,
        })

    def post(self, request, pk):
        order = get_object_or_404(Order, pk=pk)
        status = request.POST.get('status')
        valid_statuses = {choice for choice, _ in ORDER_STATUS_CHOICES}
        if status in valid_statuses:
            order.status = status
            order.save()
            send_order_status_update_email(order)
            messages.success(request, f'Order {order.order_number} status updated to {order.get_status_display()}.')
        else:
            messages.error(request, 'Invalid status.')
        return redirect('dashboard:order_detail', pk=order.pk)


@method_decorator(staff_member_required(login_url=reverse_lazy('dashboard:login')), name='dispatch')
class CategoryListView(View):
    def get(self, request):
        return render(request, 'dashboard/category_list.html', {
            'categories': Category.objects.all(),
        })


@method_decorator(staff_member_required(login_url=reverse_lazy('dashboard:login')), name='dispatch')
class CategoryCreateView(View):
    """Doubles as a standalone dashboard page and as the target of the
    product form's "+ New category" modal (?modal=1) -- the modal path
    renders a tiny postMessage-relay template instead of redirecting, so
    the product form can add the new option to its category <select>
    in place rather than losing whatever the user had already typed by
    reloading the whole page.
    """

    def get(self, request):
        is_modal = bool(request.GET.get('modal'))
        template = 'dashboard/category_form_modal.html' if is_modal else 'dashboard/category_form.html'
        return render(request, template, {'form': CategoryForm(), 'is_edit': False})

    def post(self, request):
        is_modal = request.POST.get('modal') == '1'
        form = CategoryForm(request.POST)
        if form.is_valid():
            category = form.save()
            if is_modal:
                return render(request, 'dashboard/_category_form_success.html', {'category': category})
            messages.success(request, 'Category created.')
            return redirect('dashboard:category_list')
        template = 'dashboard/category_form_modal.html' if is_modal else 'dashboard/category_form.html'
        return render(request, template, {'form': form, 'is_edit': False})


@method_decorator(staff_member_required(login_url=reverse_lazy('dashboard:login')), name='dispatch')
class CategoryEditView(View):
    def get(self, request, pk):
        category = get_object_or_404(Category, pk=pk)
        form = CategoryForm(instance=category)
        if request.GET.get('modal'):
            return render(request, 'dashboard/_modal_form.html', {
                'form': form, 'modal_title': f'Edit {category.name}', 'submit_label': 'Save Changes',
            })
        return render(request, 'dashboard/category_form.html', {
            'form': form, 'is_edit': True, 'category': category,
        })

    def post(self, request, pk):
        category = get_object_or_404(Category, pk=pk)
        is_modal = request.POST.get('modal') == '1'
        form = CategoryForm(request.POST, instance=category)
        if form.is_valid():
            form.save()
            if is_modal:
                return render(request, 'dashboard/_form_success.html')
            messages.success(request, 'Category updated.')
            return redirect('dashboard:category_list')
        if is_modal:
            return render(request, 'dashboard/_modal_form.html', {
                'form': form, 'modal_title': f'Edit {category.name}', 'submit_label': 'Save Changes',
            })
        return render(request, 'dashboard/category_form.html', {
            'form': form, 'is_edit': True, 'category': category,
        })


@method_decorator(staff_member_required(login_url=reverse_lazy('dashboard:login')), name='dispatch')
class CategoryDeleteView(View):
    def post(self, request, pk):
        category = get_object_or_404(Category, pk=pk)
        if category.products.exists():
            return redirect('dashboard:category_delete_blocked', pk=category.pk)
        name = category.name
        category.delete()
        messages.success(request, f'Category "{name}" deleted.')
        return redirect('dashboard:category_list')


@method_decorator(staff_member_required(login_url=reverse_lazy('dashboard:login')), name='dispatch')
class CategoryDeleteBlockedView(View):
    def get(self, request, pk):
        category = get_object_or_404(Category, pk=pk)
        return render(request, 'dashboard/category_delete_blocked.html', {
            'category': category,
            'products': category.products.all(),
            'other_categories': Category.objects.exclude(pk=category.pk),
        })


@method_decorator(staff_member_required(login_url=reverse_lazy('dashboard:login')), name='dispatch')
class CategoryReassignProductView(View):
    def post(self, request, pk, product_pk):
        category = get_object_or_404(Category, pk=pk)
        product = get_object_or_404(Product, pk=product_pk, category=category)
        new_category = get_object_or_404(Category, pk=request.POST.get('new_category'))
        product.category = new_category
        product.save()
        invalidate_product_cache(product)
        messages.success(request, f'"{product.name}" moved to "{new_category.name}".')
        if category.products.exists():
            return redirect('dashboard:category_delete_blocked', pk=category.pk)
        return redirect('dashboard:category_list')


@method_decorator(staff_member_required(login_url=reverse_lazy('dashboard:login')), name='dispatch')
class CategoryUnpublishProductView(View):
    def post(self, request, pk, product_pk):
        category = get_object_or_404(Category, pk=pk)
        product = get_object_or_404(Product, pk=product_pk, category=category)
        product.is_active = False
        product.save()
        invalidate_product_cache(product)
        messages.success(request, f'"{product.name}" unpublished.')
        return redirect('dashboard:category_delete_blocked', pk=category.pk)


@method_decorator(staff_member_required(login_url=reverse_lazy('dashboard:login')), name='dispatch')
class ProductListView(View):
    def get(self, request):
        products_qs = Product.objects.select_related('category').all()

        query = request.GET.get('q', '').strip()
        if query:
            products_qs = products_qs.filter(name__icontains=query)

        category_slug = request.GET.get('category', '')
        if category_slug:
            products_qs = products_qs.filter(category__slug=category_slug)

        status = request.GET.get('status', '')
        if status == 'active':
            products_qs = products_qs.filter(is_active=True)
        elif status == 'inactive':
            products_qs = products_qs.filter(is_active=False)

        paginator = Paginator(products_qs, DASHBOARD_PAGE_SIZE)
        page_obj = paginator.get_page(request.GET.get('page'))
        return render(request, 'dashboard/product_list.html', {
            'products': page_obj, 'page_obj': page_obj, 'query': query,
            'categories': Category.objects.all(), 'selected_category': category_slug, 'selected_status': status,
        })


@method_decorator(staff_member_required(login_url=reverse_lazy('dashboard:login')), name='dispatch')
class ProductCreateView(View):
    def get(self, request):
        return render(request, 'dashboard/product_form.html', {
            'form': ProductForm(), 'formset': ProductImageFormSet(), 'is_edit': False,
        })

    def post(self, request):
        form = ProductForm(request.POST, request.FILES)
        formset = ProductImageFormSet(request.POST, request.FILES)
        if form.is_valid() and formset.is_valid():
            with transaction.atomic():
                product = form.save()
                formset.instance = product
                formset.save()
            messages.success(request, 'Product created.')
            return redirect('dashboard:product_list')
        return render(request, 'dashboard/product_form.html', {
            'form': form, 'formset': formset, 'is_edit': False,
        })


@method_decorator(staff_member_required(login_url=reverse_lazy('dashboard:login')), name='dispatch')
class ProductEditView(View):
    def get(self, request, pk):
        product = get_object_or_404(Product, pk=pk)
        form = ProductForm(instance=product)
        if request.GET.get('modal'):
            return render(request, 'dashboard/_modal_form.html', {
                'form': form, 'modal_title': f'Edit {product.name}', 'submit_label': 'Save Changes',
            })
        return render(request, 'dashboard/product_form.html', {
            'form': form, 'formset': ProductImageFormSet(instance=product), 'is_edit': True, 'product': product,
        })

    def post(self, request, pk):
        product = get_object_or_404(Product, pk=pk)
        is_modal = request.POST.get('modal') == '1'
        form = ProductForm(request.POST, request.FILES, instance=product)

        if is_modal:
            if form.is_valid():
                form.save()
                invalidate_product_cache(product)
                return render(request, 'dashboard/_form_success.html')
            return render(request, 'dashboard/_modal_form.html', {
                'form': form, 'modal_title': f'Edit {product.name}', 'submit_label': 'Save Changes',
            })

        formset = ProductImageFormSet(request.POST, request.FILES, instance=product)
        if form.is_valid() and formset.is_valid():
            with transaction.atomic():
                form.save()
                formset.save()
            invalidate_product_cache(product)
            messages.success(request, 'Product updated.')
            return redirect('dashboard:product_list')
        return render(request, 'dashboard/product_form.html', {
            'form': form, 'formset': formset, 'is_edit': True, 'product': product,
        })


@method_decorator(staff_member_required(login_url=reverse_lazy('dashboard:login')), name='dispatch')
class ProductDeleteView(View):
    def post(self, request, pk):
        product = get_object_or_404(Product, pk=pk)
        name = product.name
        invalidate_product_cache(product)
        product.delete()
        messages.success(request, f'Product "{name}" deleted.')
        return redirect('dashboard:product_list')


@method_decorator(staff_member_required(login_url=reverse_lazy('dashboard:login')), name='dispatch')
class LiveStatsView(View):
    def get(self, request):
        # Falls back to a direct (uncached) computation if the background
        # thread hasn't completed its first cycle yet -- e.g. right after
        # a fresh gunicorn worker boot -- so the endpoint never returns
        # empty just because the poll loop hasn't caught up.
        stats = get_cached_stats() or compute_stats()
        return JsonResponse(stats)


@method_decorator(staff_member_required(login_url=reverse_lazy('dashboard:login')), name='dispatch')
class AnalyticsDataView(View):
    def get(self, request):
        period = request.GET.get('period', 'daily')
        return JsonResponse(dashboard_analytics(period))


@method_decorator(staff_member_required(login_url=reverse_lazy('dashboard:login')), name='dispatch')
class PromotionListView(View):
    def get(self, request):
        return render(request, 'dashboard/promotion_list.html', {
            'promotions': Promotion.objects.all(),
        })


@method_decorator(staff_member_required(login_url=reverse_lazy('dashboard:login')), name='dispatch')
class PromotionCreateView(View):
    def get(self, request):
        return render(request, 'dashboard/promotion_form.html', {'form': PromotionForm(), 'is_edit': False})

    def post(self, request):
        form = PromotionForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, 'Promotion created.')
            return redirect('dashboard:promotion_list')
        return render(request, 'dashboard/promotion_form.html', {'form': form, 'is_edit': False})


@method_decorator(staff_member_required(login_url=reverse_lazy('dashboard:login')), name='dispatch')
class PromotionEditView(View):
    def get(self, request, pk):
        promotion = get_object_or_404(Promotion, pk=pk)
        form = PromotionForm(instance=promotion)
        if request.GET.get('modal'):
            return render(request, 'dashboard/_modal_form.html', {
                'form': form, 'modal_title': f'Edit {promotion.title}', 'submit_label': 'Save Changes',
            })
        return render(request, 'dashboard/promotion_form.html', {
            'form': form, 'is_edit': True, 'promotion': promotion,
        })

    def post(self, request, pk):
        promotion = get_object_or_404(Promotion, pk=pk)
        is_modal = request.POST.get('modal') == '1'
        form = PromotionForm(request.POST, request.FILES, instance=promotion)
        if form.is_valid():
            form.save()
            if is_modal:
                return render(request, 'dashboard/_form_success.html')
            messages.success(request, 'Promotion updated.')
            return redirect('dashboard:promotion_list')
        if is_modal:
            return render(request, 'dashboard/_modal_form.html', {
                'form': form, 'modal_title': f'Edit {promotion.title}', 'submit_label': 'Save Changes',
            })
        return render(request, 'dashboard/promotion_form.html', {
            'form': form, 'is_edit': True, 'promotion': promotion,
        })


@method_decorator(staff_member_required(login_url=reverse_lazy('dashboard:login')), name='dispatch')
class PromotionDeleteView(View):
    def post(self, request, pk):
        promotion = get_object_or_404(Promotion, pk=pk)
        title = promotion.title
        promotion.delete()
        messages.success(request, f'Promotion "{title}" deleted.')
        return redirect('dashboard:promotion_list')


@method_decorator(staff_member_required(login_url=reverse_lazy('dashboard:login')), name='dispatch')
class DeliveryLocationListView(View):
    def get(self, request):
        return render(request, 'dashboard/delivery_location_list.html', {
            'locations': DeliveryLocation.objects.all(),
        })


@method_decorator(staff_member_required(login_url=reverse_lazy('dashboard:login')), name='dispatch')
class DeliveryLocationCreateView(View):
    def get(self, request):
        return render(request, 'dashboard/delivery_location_form.html', {
            'form': DeliveryLocationForm(), 'is_edit': False,
        })

    def post(self, request):
        form = DeliveryLocationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Delivery location created.')
            return redirect('dashboard:delivery_location_list')
        return render(request, 'dashboard/delivery_location_form.html', {'form': form, 'is_edit': False})


@method_decorator(staff_member_required(login_url=reverse_lazy('dashboard:login')), name='dispatch')
class DeliveryLocationEditView(View):
    def get(self, request, pk):
        location = get_object_or_404(DeliveryLocation, pk=pk)
        form = DeliveryLocationForm(instance=location)
        if request.GET.get('modal'):
            return render(request, 'dashboard/_modal_form.html', {
                'form': form, 'modal_title': f'Edit {location.name}', 'submit_label': 'Save Changes',
            })
        return render(request, 'dashboard/delivery_location_form.html', {
            'form': form, 'is_edit': True, 'location': location,
        })

    def post(self, request, pk):
        location = get_object_or_404(DeliveryLocation, pk=pk)
        is_modal = request.POST.get('modal') == '1'
        form = DeliveryLocationForm(request.POST, instance=location)
        if form.is_valid():
            form.save()
            if is_modal:
                return render(request, 'dashboard/_form_success.html')
            messages.success(request, 'Delivery location updated.')
            return redirect('dashboard:delivery_location_list')
        if is_modal:
            return render(request, 'dashboard/_modal_form.html', {
                'form': form, 'modal_title': f'Edit {location.name}', 'submit_label': 'Save Changes',
            })
        return render(request, 'dashboard/delivery_location_form.html', {
            'form': form, 'is_edit': True, 'location': location,
        })


@method_decorator(staff_member_required(login_url=reverse_lazy('dashboard:login')), name='dispatch')
class DeliveryLocationDeleteView(View):
    def post(self, request, pk):
        location = get_object_or_404(DeliveryLocation, pk=pk)
        name = location.name
        location.delete()
        messages.success(request, f'Delivery location "{name}" deleted.')
        return redirect('dashboard:delivery_location_list')


@method_decorator(staff_member_required(login_url=reverse_lazy('dashboard:login')), name='dispatch')
class OrderSetDeliveryFeeView(View):
    def post(self, request, pk):
        order = get_object_or_404(Order, pk=pk)
        try:
            fee = Decimal(request.POST.get('delivery_fee', ''))
        except (InvalidOperation, TypeError):
            messages.error(request, 'Enter a valid delivery fee.')
            return redirect('dashboard:order_detail', pk=order.pk)

        order.delivery_fee = fee
        order.delivery_fee_pending = False
        order.total = order.subtotal + fee
        order.save()
        messages.success(request, f'Delivery fee set to ${fee} for order {order.order_number}.')
        return redirect('dashboard:order_detail', pk=order.pk)


@method_decorator(staff_member_required(login_url=reverse_lazy('dashboard:login')), name='dispatch')
class UserListView(View):
    def get(self, request):
        users_qs = User.objects.all().order_by('-date_joined')

        query = request.GET.get('q', '').strip()
        if query:
            users_qs = users_qs.filter(
                Q(username__icontains=query) | Q(email__icontains=query)
                | Q(first_name__icontains=query) | Q(last_name__icontains=query)
            )

        role = request.GET.get('role')
        if role == 'staff':
            users_qs = users_qs.filter(is_staff=True)
        elif role == 'customer':
            users_qs = users_qs.filter(is_staff=False)

        status = request.GET.get('status')
        if status == 'active':
            users_qs = users_qs.filter(is_active=True)
        elif status == 'inactive':
            users_qs = users_qs.filter(is_active=False)

        paginator = Paginator(users_qs, DASHBOARD_PAGE_SIZE)
        page_obj = paginator.get_page(request.GET.get('page'))
        return render(request, 'dashboard/user_list.html', {
            'users': page_obj, 'page_obj': page_obj,
            'query': query, 'role': role or '', 'status': status or '',
        })


@method_decorator(staff_member_required(login_url=reverse_lazy('dashboard:login')), name='dispatch')
class UserCreateView(View):
    def get(self, request):
        return render(request, 'dashboard/user_form.html', {'form': DashboardUserCreateForm(), 'is_edit': False})

    def post(self, request):
        form = DashboardUserCreateForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'User created.')
            return redirect('dashboard:user_list')
        return render(request, 'dashboard/user_form.html', {'form': form, 'is_edit': False})


@method_decorator(staff_member_required(login_url=reverse_lazy('dashboard:login')), name='dispatch')
class UserEditView(View):
    def get(self, request, pk):
        user_obj = get_object_or_404(User, pk=pk)
        form = DashboardUserEditForm(instance=user_obj)
        if request.GET.get('modal'):
            return render(request, 'dashboard/_modal_form.html', {
                'form': form, 'modal_title': f'Edit {user_obj.username}', 'submit_label': 'Save Changes',
            })
        return render(request, 'dashboard/user_form.html', {
            'form': form, 'is_edit': True, 'user_obj': user_obj,
        })

    def post(self, request, pk):
        user_obj = get_object_or_404(User, pk=pk)
        is_modal = request.POST.get('modal') == '1'
        form = DashboardUserEditForm(request.POST, instance=user_obj)
        if form.is_valid():
            form.save()
            if is_modal:
                return render(request, 'dashboard/_form_success.html')
            messages.success(request, 'User updated.')
            return redirect('dashboard:user_list')
        if is_modal:
            return render(request, 'dashboard/_modal_form.html', {
                'form': form, 'modal_title': f'Edit {user_obj.username}', 'submit_label': 'Save Changes',
            })
        return render(request, 'dashboard/user_form.html', {
            'form': form, 'is_edit': True, 'user_obj': user_obj,
        })


@method_decorator(staff_member_required(login_url=reverse_lazy('dashboard:login')), name='dispatch')
class UserDeactivateView(View):
    def post(self, request, pk):
        user_obj = get_object_or_404(User, pk=pk)
        if user_obj.pk == request.user.pk:
            messages.error(request, "You can't deactivate your own account.")
            return redirect('dashboard:user_list')
        user_obj.is_active = False
        user_obj.save(update_fields=['is_active'])
        messages.success(request, f'{user_obj.username} deactivated.')
        return redirect('dashboard:user_list')
