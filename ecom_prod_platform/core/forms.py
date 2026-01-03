from django import forms
from django.contrib.auth.forms import AuthenticationForm
from .models import Product, ProductImage, Expense, Shipment

class LoginForm(AuthenticationForm):
    username = forms.CharField(widget=forms.TextInput(attrs={"class":"form-control", "placeholder":"Nom d'utilisateur"}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={"class":"form-control", "placeholder":"Mot de passe"}))

class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ["name", "description", "pr_t", "price", "stock_qty", "vendor", "product_identification", "buy_price", "main_image", "secondary_images", "third_images", "fourth_images", "fith_images"]
        widgets = {
            "name": forms.TextInput(attrs={"class":"form-control"}),
            "description": forms.Textarea(attrs={"class":"form-control", "rows":4}),
            "pr_t": forms.Select(attrs={"class":"form-select"}),
            "price": forms.NumberInput(attrs={"class":"form-control"}),
            "stock_qty": forms.NumberInput(attrs={"class":"form-control"}),
            "vendor": forms.Select(attrs={"class":"form-select"}),
            "product_identification": forms.NumberInput(attrs={"class":"form-control"}),
            "buy_price": forms.NumberInput(attrs={"class":"form-control"}),
        }

class ProductImageForm(forms.ModelForm):
    class Meta:
        model = ProductImage
        fields = ["image"]

class ExpenseForm(forms.ModelForm):
    class Meta:
        model = Expense
        fields = ["description", "amount", "reference", "referenced_by", "spent_at"]
        widgets = {
            "description": forms.TextInput(attrs={"class":"form-control"}),
            "amount": forms.NumberInput(attrs={"class":"form-control"}),
            "reference": forms.TextInput(attrs={"class":"form-control"}),
            "referenced_by": forms.TextInput(attrs={"class":"form-control"}),
            "spent_at": forms.DateTimeInput(attrs={"class":"form-control", "type":"datetime-local"}),
        }

class ShipmentForm(forms.ModelForm):
    class Meta:
        model = Shipment
        fields = ["vendor", "product_name", 'product_id',"qty", "unit_price", "weight_kg", "transport_price_per_kg", "is_received"]
        widgets = {
            "vendor": forms.Select(attrs={"class":"form-select"}),
            "product_name": forms.TextInput(attrs={"class":"form-control"}),
            "product_id": forms.NumberInput(attrs={"class":"form-control"}),
            "qty": forms.NumberInput(attrs={"class":"form-control"}),
            "unit_price": forms.NumberInput(attrs={"class":"form-control"}),
            "weight_kg": forms.NumberInput(attrs={"class":"form-control", "step":"0.1"}),
            "transport_price_per_kg": forms.NumberInput(attrs={"class":"form-control"}),
            "is_received": forms.CheckboxInput(attrs={"class":"form-check-input"}),
        }
