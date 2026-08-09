from django import forms

from apps.core.forms import BootstrapForm
from apps.orders.models import PAYMENT_METHOD_CHOICES, DeliveryLocation

NOT_LISTED_LABEL = "My city/town isn't listed -- call me to arrange delivery"


class CheckoutForm(BootstrapForm):
    customer_name = forms.CharField(max_length=200, label='Full name')
    customer_email = forms.EmailField(label='Email')
    customer_phone = forms.CharField(max_length=50, label='Phone')
    shipping_address = forms.CharField(widget=forms.Textarea, label='Shipping address')
    delivery_location = forms.ModelChoiceField(
        queryset=DeliveryLocation.objects.filter(is_active=True),
        required=False, label='City / Town', empty_label=NOT_LISTED_LABEL,
    )
    payment_method = forms.ChoiceField(
        choices=PAYMENT_METHOD_CHOICES, initial='cash_on_delivery', widget=forms.RadioSelect,
    )

    def __init__(self, *args, mpesa_available=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.mpesa_available = mpesa_available
        if not mpesa_available:
            # Choices stay valid for both values -- Django's ChoiceField
            # rejects the whole form as invalid for any value outside
            # `choices`, which would turn "mpesa offered but unavailable"
            # into a confusing validation error instead of a graceful
            # fallback. The template only renders the offered option(s);
            # enforcing "don't actually charge via mpesa if unavailable"
            # happens in the view, which is where mpesa_available is
            # authoritatively computed anyway.
            self.fields['payment_method'].initial = 'cash_on_delivery'


class OrderTrackingForm(BootstrapForm):
    order_number = forms.CharField(max_length=20, label='Order number')
    email = forms.EmailField(label='Email used at checkout')
