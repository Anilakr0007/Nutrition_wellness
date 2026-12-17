from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import CustomerAddress, Enquiry, ReturnRequest


class SignUpForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ("username", "email", "first_name", "last_name")


class CartQuantityForm(forms.Form):
    quantity = forms.IntegerField(min_value=0, max_value=99)


class AddToCartForm(forms.Form):
    quantity = forms.IntegerField(min_value=1, max_value=99, initial=1)


class AddressForm(forms.ModelForm):
    class Meta:
        model = CustomerAddress
        fields = (
            "full_name",
            "phone",
            "address_line_1",
            "address_line_2",
            "city",
            "region",
            "postal_code",
            "country",
            "is_default",
        )
        widgets = {
            "address_line_1": forms.TextInput(attrs={"autocomplete": "address-line1"}),
            "address_line_2": forms.TextInput(attrs={"autocomplete": "address-line2"}),
            "city": forms.TextInput(attrs={"autocomplete": "address-level2"}),
            "region": forms.TextInput(attrs={"autocomplete": "address-level1"}),
            "postal_code": forms.TextInput(attrs={"autocomplete": "postal-code"}),
            "country": forms.TextInput(attrs={"autocomplete": "country-name"}),
        }


class CheckoutForm(forms.Form):
    full_name = forms.CharField(max_length=160, label="Full name")
    email = forms.EmailField()
    phone = forms.CharField(max_length=32, required=False)
    address_line_1 = forms.CharField(max_length=200, label="Address")
    address_line_2 = forms.CharField(max_length=200, required=False, label="Address line 2")
    city = forms.CharField(max_length=100)
    region = forms.CharField(max_length=100, label="State / region")
    postal_code = forms.CharField(max_length=24)
    country = forms.CharField(max_length=80, initial="India")
    save_address = forms.BooleanField(required=False, label="Save this address to my account")


class EnquiryForm(forms.ModelForm):
    class Meta:
        model = Enquiry
        fields = (
            "enquiry_type",
            "name",
            "email",
            "organization",
            "phone",
            "message",
        )
        widgets = {
            "message": forms.Textarea(attrs={"rows": 6}),
        }


class ReturnRequestForm(forms.ModelForm):
    class Meta:
        model = ReturnRequest
        fields = ("reason", "details")
        widgets = {
            "details": forms.Textarea(attrs={"rows": 5}),
        }
