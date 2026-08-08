from django import forms

from apps.core.forms import BootstrapForm


class CheckoutForm(BootstrapForm):
    customer_name = forms.CharField(max_length=200, label='Full name')
    customer_email = forms.EmailField(label='Email')
    customer_phone = forms.CharField(max_length=50, label='Phone')
    shipping_address = forms.CharField(widget=forms.Textarea, label='Shipping address')


class OrderTrackingForm(BootstrapForm):
    order_number = forms.CharField(max_length=20, label='Order number')
    email = forms.EmailField(label='Email used at checkout')
