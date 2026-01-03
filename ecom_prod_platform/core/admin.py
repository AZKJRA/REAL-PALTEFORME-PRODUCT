from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, Product, ProductImage, Order, Expense, Shipment, ShipmentHistory

@admin.register(User)
class UserAdmin(BaseUserAdmin):
    fieldsets = BaseUserAdmin.fieldsets + (("Rôle", {"fields": ("role",)}),)

admin.site.register(Product)
admin.site.register(ProductImage)
admin.site.register(Order)
admin.site.register(Expense)
admin.site.register(Shipment)
admin.site.register(ShipmentHistory)
