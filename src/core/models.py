from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone

class User(AbstractUser):
    class Role(models.TextChoices):
        MANAGER = "MANAGER", "Manager"
        CALLCENTER = "CALLCENTER", "Call Center"
        VENDOR = "VENDOR", "Vendeur"
        DELIVERY = "DELIVERY", "Livreur"
        IT = "IT", "Informatique"
        MARKETING = "MARKETING", "Marketing"

    role = models.CharField(max_length=20, choices=Role.choices, default=Role.MANAGER)

    def is_manager(self): return self.role == self.Role.MANAGER or self.is_superuser
    def is_callcenter(self): return self.role == self.Role.CALLCENTER
    def is_vendor(self): return self.role == self.Role.VENDOR
    def is_delivery(self): return self.role == self.Role.DELIVERY


class Shipment(models.Model):
    vendor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="shipments_vendor")
    product_name = models.CharField(max_length=220, help_text="Nom du produit expédié")
    product_id = models.PositiveIntegerField(help_text="ID du produit expédié", unique=True)
    qty = models.PositiveIntegerField(default=1)
    weight_kg = models.FloatField(default=1.0)
    transport_price_per_kg = models.PositiveIntegerField(default=0)
    unit_price = models.PositiveIntegerField(default=0)  # prix unitaire colis (CFA)
    total_price = models.PositiveIntegerField(default=0)  # prix total colis
    total_to_pay = models.PositiveIntegerField(default=0)  # transport + prix colis

    created_at = models.DateTimeField(auto_now_add=True)
    added_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="shipments_added")
    is_received = models.BooleanField(default=False)
    received_at = models.DateTimeField(null=True, blank=True)

    is_canceled = models.BooleanField(default=False)
    canceled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [models.Index(fields=["created_at", "is_received", "is_canceled"])]
        ordering = ["-created_at"]

    def recompute(self):
        self.total_price = int(self.unit_price) * int(self.qty)
        transport = float(self.weight_kg) * int(self.transport_price_per_kg)
        self.total_to_pay = int(self.total_price + transport)

    def __str__(self):

        return f" - Shipment #{self.id} - Product: {self.product_name} (ID {self.product_id}) - Qty: {self.qty} - Vendor: {self.vendor.get_full_name() or self.vendor.username if self.vendor else 'N/A'}"



class Product(models.Model):
    name = models.CharField(max_length=220, blank=True, null=True)
    pr_t = models.ForeignKey(Shipment, on_delete=models.PROTECT, related_name="products_shipment", null=True, blank=True)
    product_identification = models.PositiveIntegerField(null=True, blank=True, help_text="Identifiant unique du produit")
    description = models.TextField(blank=True)
    price = models.PositiveIntegerField(help_text="Prix de vente (CFA)", null=True, blank=True, default=0)
    stock_qty = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="products_created")

    # Pour vendeurs (prix achat chez vendeur, stats)
    vendor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="vendor_products")
    buy_price = models.PositiveIntegerField(default=0, help_text="Prix d'achat chez vendeur (CFA)")

    main_image = models.ImageField(upload_to="products/", null=True, blank=True)
    secondary_images = models.ImageField(upload_to="products/secondary/", null=True, blank=True)
    third_images = models.ImageField(upload_to="products/tertiary/", null=True, blank=True)
    fourth_images = models.ImageField(upload_to="products/quaternary/", null=True, blank=True)
    fith_images = models.ImageField(upload_to="products/quinary/", null=True, blank=True)

    def __str__(self):
        return f"{self.name} (ID {self.id})"
    
    def get_product_id(self):
        if self.pr_t:
            return self.pr_t.product_id
        
        
    
    def get_quantity_product(self):
        if self.pr_t:
            return self.pr_t.qty
        return 0

    def get_vendor_name(self):
        if self.pr_t and self.pr_t.vendor:
            return self.pr_t.vendor.get_full_name() or self.pr_t.vendor.username
        
    def get_product_name(self):
        if self.pr_t:
            return self.pr_t.product_name
        
    def get_buy_price(self):
        if self.pr_t:
            return self.pr_t.unit_price
        
    def save(self, *args, **kwargs):
        self.product_identification = self.get_product_id()
        self.stock_qty = self.get_quantity_product() or 0
        self.vendor_name = self.get_vendor_name() or ""
        self.name = self.get_product_name() or self.name
        self.buy_price = self.get_buy_price() or 0
        super().save(*args, **kwargs)

class ProductImage(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(upload_to="products/secondary/")
    created_at = models.DateTimeField(auto_now_add=True)

class Order(models.Model):
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="orders")
    qty = models.PositiveIntegerField(default=1)
    customer_name = models.CharField(max_length=140)
    customer_phone = models.CharField(max_length=40)
    unit_price = models.PositiveIntegerField()  # snapshot
    total_price = models.PositiveIntegerField()

    created_at = models.DateTimeField(auto_now_add=True)

    # États
    is_confirmed = models.BooleanField(default=False)
    confirmed_at = models.DateTimeField(null=True, blank=True)
    confirmed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="orders_confirmed")

    is_validated = models.BooleanField(default=False)
    validated_at = models.DateTimeField(null=True, blank=True)
    validated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="orders_validated")

    is_delivered = models.BooleanField(default=False)
    delivered_at = models.DateTimeField(null=True, blank=True)
    delivered_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="orders_delivered")

    is_canceled = models.BooleanField(default=False)
    canceled_at = models.DateTimeField(null=True, blank=True)
    canceled_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="orders_canceled")
    cancel_reason = models.CharField(max_length=255, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=["created_at"]),
            models.Index(fields=["is_confirmed", "is_validated", "is_delivered", "is_canceled"]),
            models.Index(fields=["customer_phone"]),
        ]
        ordering = ["-created_at"]

    @property
    def status_label(self):
        if self.is_canceled:
            return "Annulée"
        if self.is_delivered:
            return "Livrée"
        if self.is_validated:
            return "Validée"
        if self.is_confirmed:
            return "Confirmée"
        return "En attente"

    @property
    def is_pending(self):
        return (not self.is_confirmed) and (not self.is_canceled)

    def confirm(self, user: User):
        if self.is_canceled: 
            return
        self.is_confirmed = True
        self.confirmed_at = timezone.now()
        self.confirmed_by = user

    def validate(self, user: User):
        if self.is_canceled:
            return
        # règle: confirmé puis validé
        self.is_confirmed = True
        if not self.confirmed_at:
            self.confirmed_at = timezone.now()
            self.confirmed_by = user
        self.is_validated = True
        self.validated_at = timezone.now()
        self.validated_by = user

    def deliver(self, user: User):
        if self.is_canceled:
            return
        # règle: confirmé + validé + livré
        self.is_confirmed = True
        if not self.confirmed_at:
            self.confirmed_at = timezone.now()
            self.confirmed_by = user
        self.is_validated = True
        if not self.validated_at:
            self.validated_at = timezone.now()
            self.validated_by = user
        self.is_delivered = True
        self.delivered_at = timezone.now()
        self.delivered_by = user

    def cancel(self, user: User, reason=""):
        self.is_canceled = True
        self.canceled_at = timezone.now()
        self.canceled_by = user
        self.cancel_reason = (reason or "")[:255]

class Expense(models.Model):
    description = models.CharField(max_length=255)
    amount = models.PositiveIntegerField(help_text="Montant (CFA)")
    reference = models.CharField(max_length=120, blank=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="expenses_created")
    referenced_by = models.CharField(max_length=140, help_text="Nom de la personne qui référence la dépense")
    spent_at = models.DateTimeField(default=timezone.now)

    class Meta:
        indexes = [models.Index(fields=["spent_at"])]
        ordering = ["-spent_at"]


class ShipmentHistory(models.Model):
    """
    Snapshot analytics pour l'historique expéditions.
    """
    product = models.ForeignKey(Shipment, on_delete=models.CASCADE, related_name="shipment_history")
    vendor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="shipment_history_vendor")
    buy_price = models.PositiveIntegerField(default=0)
    sales_day = models.PositiveIntegerField(default=0)
    sales_month = models.PositiveIntegerField(default=0)
    sale_price = models.PositiveIntegerField(default=0)
    cancellations = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
