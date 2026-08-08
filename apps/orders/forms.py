from django import forms


class CheckoutForm(forms.Form):
    customer_name = forms.CharField(max_length=200, label='Full name')
    customer_email = forms.EmailField(label='Email')
    customer_phone = forms.CharField(max_length=50, label='Phone')
    shipping_address = forms.CharField(widget=forms.Textarea, label='Shipping address')


class OrderTrackingForm(forms.Form):
    order_number = forms.CharField(max_length=20, label='Order number')
    email = forms.EmailField(label='Email used at checkout')
