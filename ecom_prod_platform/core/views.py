from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Sum, Count
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.core.paginator import Paginator
from django.http import HttpResponseForbidden, HttpRequest

from .decorators import manager_required, manager_or_callcenter, manager_or_vendor
from .forms import LoginForm, ProductForm, ExpenseForm, ShipmentForm
from .models import Product, ProductImage, Order, Expense, Shipment, ShipmentHistory, User

# -------------------------
# AUTH
# -------------------------
def login_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = LoginForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.get_user()
        login(request, user)
        return redirect("dashboard")
    return render(request, "auth/login.html", {"form": form})

@login_required
def logout_view(request):
    if request.method == "POST":
        logout(request)
        return redirect("login")
    return render(request, "auth/logout.html")

# -------------------------
# PUBLIC SHOP
# -------------------------
def product_list(request):
    qs = Product.objects.all().order_by("-created_at")

    q = request.GET.get("q", "").strip()
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(description__icontains=q) | Q(id__icontains=q))

    # Filtres
    min_price = request.GET.get("min_price")
    max_price = request.GET.get("max_price")
    if min_price:
        try: qs = qs.filter(price__gte=int(min_price))
        except: pass
    if max_price:
        try: qs = qs.filter(price__lte=int(max_price))
        except: pass

    # Date (YYYY-MM-DD)
    date_from = request.GET.get("date_from")
    date_to = request.GET.get("date_to")
    if date_from:
        qs = qs.filter(created_at__date__gte=date_from)
    if date_to:
        qs = qs.filter(created_at__date__lte=date_to)

    paginator = Paginator(qs, 12)
    page = request.GET.get("page")
    products = paginator.get_page(page)
    return render(request, "public/product_list.html", {"products": products, "q": q})

def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk)
    secondary = list(product.images.all()[:2])
    return render(request, "public/product_detail.html", {"product": product, "secondary": secondary})

def place_order(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method != "POST":
        return redirect("product_detail", pk=pk)

    try:
        qty = int(request.POST.get("qty", "1"))
        qty = max(1, qty)
    except:
        qty = 1

    customer_name = (request.POST.get("customer_name") or "").strip()[:140]
    customer_phone = (request.POST.get("customer_phone") or "").strip()[:40]

    if not customer_name or not customer_phone:
        messages.error(request, "Veuillez remplir le nom et le téléphone.")
        return redirect("product_detail", pk=pk)

    unit_price = int(product.price)
    total = unit_price * qty

    Order.objects.create(
        product=product,
        qty=qty,
        customer_name=customer_name,
        customer_phone=customer_phone,
        unit_price=unit_price,
        total_price=total,
    )

    messages.success(request, "Commande envoyée ! Notre call-center va vous appeler pour confirmer.")
    return redirect("product_list")

# -------------------------
# DASHBOARD
# -------------------------
@login_required
@manager_required
def dashboard(request):
    # KPI déjà via context processor, mais on ajoute top produits / tendances
    top_products = (
        Order.objects.filter(is_validated=True, is_canceled=False)
        .values("product__name")
        .annotate(total=Sum("total_price"), count=Count("id"))
        .order_by("-total")[:6]
    )
    return render(request, "dashboard/dashboard.html", {"top_products": top_products})

# -------------------------
# PRODUCTS ADMIN (MANAGER)
# -------------------------
@login_required
@manager_required
def products_admin_list(request):
    qs = Product.objects.all().select_related("created_by", "vendor").order_by("-created_at")
    paginator = Paginator(qs, 20)
    products = paginator.get_page(request.GET.get("page"))
    return render(request, "dashboard/products_admin_list.html", {"products": products})

@login_required
@manager_required
def product_create(request):
    form = ProductForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        obj.created_by = request.user
        obj.save()
        messages.success(request, "Produit ajouté.")
        return redirect("products_admin_list")
    return render(request, "dashboard/product_form.html", {"form": form, "title": "Ajouter un produit"})

@login_required
@manager_required
def product_update(request, pk):
    obj = get_object_or_404(Product, pk=pk)
    form = ProductForm(request.POST or None, request.FILES or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Produit modifié.")
        return redirect("products_admin_list")
    return render(request, "dashboard/product_form.html", {"form": form, "title": "Modifier le produit"})

@login_required
@manager_required
def product_delete(request, pk):
    obj = get_object_or_404(Product, pk=pk)
    if request.method == "POST":
        obj.delete()
        messages.success(request, "Produit supprimé.")
        return redirect("products_admin_list")
    messages.error(request, "Action invalide.")
    return redirect("products_admin_list")

# -------------------------
# ORDERS
# -------------------------
@login_required
@manager_or_callcenter
def orders_all(request):
    qs = Order.objects.select_related("product", "confirmed_by", "validated_by", "delivered_by").all()

    # Recherche
    q = request.GET.get("q", "").strip()
    if q:
        qs = qs.filter(
            Q(product__name__icontains=q) |
            Q(customer_name__icontains=q) |
            Q(customer_phone__icontains=q) |
            Q(product__id__icontains=q) |
            Q(id__icontains=q)
        )

    # Filtre dates
    date_from = request.GET.get("date_from")
    date_to = request.GET.get("date_to")
    if date_from:
        qs = qs.filter(created_at__date__gte=date_from)
    if date_to:
        qs = qs.filter(created_at__date__lte=date_to)

    qs = qs.order_by("-created_at")
    paginator = Paginator(qs, 25)
    orders = paginator.get_page(request.GET.get("page"))

    return render(request, "dashboard/orders_all.html", {"orders": orders, "q": q})

@login_required
@manager_or_callcenter
def orders_filtered(request, filter_name):
    qs = Order.objects.select_related("product", "confirmed_by", "validated_by", "delivered_by").all()

    if filter_name == "pending":
        qs = qs.filter(is_confirmed=False, is_canceled=False)
        title = "Commandes en attente"
    elif filter_name == "confirmed":
        qs = qs.filter(is_confirmed=True, is_canceled=False)
        title = "Commandes confirmées"
    elif filter_name == "validated":
        qs = qs.filter(is_validated=True, is_canceled=False)
        title = "Commandes validées"
    elif filter_name == "delivered":
        qs = qs.filter(is_delivered=True, is_canceled=False)
        title = "Commandes livrées"
    elif filter_name == "canceled":
        qs = qs.filter(is_canceled=True)
        title = "Commandes annulées"
    else:
        return redirect("orders_all")

    paginator = Paginator(qs.order_by("-created_at"), 25)
    orders = paginator.get_page(request.GET.get("page"))
    return render(request, "dashboard/orders_filtered.html", {"orders": orders, "title": title, "filter_name": filter_name})

@login_required
@manager_or_callcenter
def order_detail(request, pk):
    order = get_object_or_404(Order.objects.select_related("product"), pk=pk)
    user = request.user
    return render(request, "dashboard/order_detail.html", {"order": order, 'user':user})

@login_required
@manager_or_callcenter
def order_confirm(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if order.is_canceled:
        messages.error(request, "Commande déjà annulée.")
        return redirect("orders_all")
    order.confirm(request.user)
    order.save()
    messages.success(request, "Commande confirmée.")
    return redirect(request.META.get("HTTP_REFERER", "orders_all"))

@login_required
@manager_required
def order_validate(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if order.is_canceled:
        messages.error(request, "Commande déjà annulée.")
        return redirect("orders_all")
    order.validate(request.user)
    order.save()
    messages.success(request, "Commande validée.")
    return redirect(request.META.get("HTTP_REFERER", "orders_all"))

@login_required
@manager_required
def order_deliver(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if order.is_canceled:
        messages.error(request, "Commande déjà annulée.")
        return redirect("orders_all")
    order.deliver(request.user)
    order.save()
    messages.success(request, "Commande livrée.")
    return redirect(request.META.get("HTTP_REFERER", "orders_all"))

@login_required
@manager_or_callcenter
def order_cancel(request, pk):
    order = get_object_or_404(Order, pk=pk)
    reason = (request.POST.get("reason") or "").strip() if request.method == "POST" else ""
    order.cancel(request.user, reason=reason)
    order.save()
    messages.success(request, "Commande annulée.")
    return redirect(request.META.get("HTTP_REFERER", "orders_all"))

# -------------------------
# EXPENSES (MANAGER)
# -------------------------
@login_required
@manager_required
def expenses_list(request):
    qs = Expense.objects.select_related("created_by").all()
    paginator = Paginator(qs, 25)
    expenses = paginator.get_page(request.GET.get("page"))
    return render(request, "dashboard/expenses_list.html", {"expenses": expenses})

@login_required
@manager_required
def expense_create(request):
    form = ExpenseForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        obj.created_by = request.user
        obj.save()
        messages.success(request, "Dépense ajoutée.")
        return redirect("expenses_list")
    return render(request, "dashboard/expense_form.html", {"form": form, "title":"Ajouter une dépense"})

@login_required
@manager_required
def expense_update(request, pk):
    obj = get_object_or_404(Expense, pk=pk)
    form = ExpenseForm(request.POST or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        updated = form.save(commit=False)
        # garde l'auteur
        updated.created_by = obj.created_by
        updated.save()
        messages.success(request, "Dépense modifiée.")
        return redirect("expenses_list")
    return render(request, "dashboard/expense_form.html", {"form": form, "title":"Modifier la dépense"})

@login_required
@manager_required
def expense_delete(request, pk):
    obj = get_object_or_404(Expense, pk=pk)
    if request.method == "POST":
        obj.delete()
        messages.success(request, "Dépense supprimée.")
    return redirect("expenses_list")

# -------------------------
# SHIPMENTS (MANAGER + VENDOR)
# - Vendor voit seulement ses expéditions et peut en ajouter
# -------------------------
@login_required
@manager_or_vendor
def shipments_list(request):
    qs = Shipment.objects.select_related("vendor", "added_by").all()
    if request.user.is_vendor() and not request.user.is_superuser:
        qs = qs.filter(Q(vendor=request.user) | Q(added_by=request.user))

    paginator = Paginator(qs, 25)
    shipments = paginator.get_page(request.GET.get("page"))
    return render(request, "dashboard/shipments_list.html", {"shipments": shipments})

@login_required
@manager_or_vendor
def shipment_create(request):
    form = ShipmentForm(request.POST or None)
    if request.user.is_vendor() and not request.user.is_superuser:
        # vendor crée pour lui-même
        form.fields["vendor"].required = False

    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        obj.added_by = request.user
        if request.user.is_vendor() and not request.user.is_superuser:
            obj.vendor = request.user
        obj.recompute()
        if obj.is_received:
            obj.received_at = timezone.now()
        obj.save()
        messages.success(request, "Colis ajouté.")
        orders_validated = Order.objects.filter(product__name=obj.product_name, is_validated=True, is_canceled=False)
        total_orders_qty = orders_validated.aggregate(s=Sum("qty"))["s"] or 0
        orders_canceled = Order.objects.filter(product__name=obj.product_name, is_canceled=True)
        total_canceled_qty = orders_canceled.aggregate(s=Sum("qty"))["s"]
        total_sales_month = Order.objects.filter(product__name=obj.product_name, is_validated=True, is_canceled=False, created_at__gte=timezone.now()-timezone.timedelta(days=30)).aggregate(s=Sum("qty"))["s"] or 0
        total_sales_day = Order.objects.filter(product__name=obj.product_name, is_validated=True, is_canceled=False, created_at__date=timezone.now().date()).aggregate(s=Sum("qty"))["s"] or 0
        price = obj.unit_price or 0
        products_shipped_price = Product.objects.filter(name=obj.product_name, vendor=obj.vendor).first()
        if products_shipped_price:
            price = products_shipped_price.price or 0
        ShipmentHistory.objects.create(product=obj, vendor=obj.vendor, buy_price=price, sales_day=total_sales_day, sales_month=total_sales_month, sale_price=price, cancellations=total_canceled_qty or 0)

        return redirect("shipments_list")
    return render(request, "dashboard/shipment_form.html", {"form": form, "title": "Ajouter un colis"})

@login_required
@manager_or_vendor
def shipment_update(request, pk):
    obj = get_object_or_404(Shipment, pk=pk)
    if request.user.is_vendor() and not request.user.is_superuser:
        if obj.vendor_id != request.user.id and obj.added_by_id != request.user.id:
            messages.error(request, "Accès refusé.")
            return redirect("shipments_list")

    form = ShipmentForm(request.POST or None, instance=obj)
    if request.user.is_vendor() and not request.user.is_superuser:
        form.fields["vendor"].disabled = True

    if request.method == "POST" and form.is_valid():
        updated = form.save(commit=False)
        if request.user.is_vendor() and not request.user.is_superuser:
            updated.vendor = obj.vendor
        updated.recompute()
        if updated.is_received and not updated.received_at:
            updated.received_at = timezone.now()
        if (not updated.is_received) and updated.received_at:
            updated.received_at = None
        updated.save()
        messages.success(request, "Colis modifié.")
        return redirect("shipments_list")
    return render(request, "dashboard/shipment_form.html", {"form": form, "title": "Modifier le colis"})

@login_required
@manager_or_vendor
def shipment_delete(request, pk):
    obj = get_object_or_404(Shipment, pk=pk)
    if request.user.is_vendor() and not request.user.is_superuser:
        if obj.vendor_id != request.user.id and obj.added_by_id != request.user.id:
            messages.error(request, "Accès refusé.")
            return redirect("shipments_list")
    if request.method == "POST":
        obj.is_canceled = True
        obj.canceled_at = timezone.now()
        obj.save()
        messages.success(request, "Colis annulé.")
    return redirect("shipments_list")

@login_required
@manager_or_vendor
def shipment_toggle_received(request, pk):
    obj = get_object_or_404(Shipment, pk=pk)
    if request.user.is_vendor() and not request.user.is_superuser:
        if obj.vendor_id != request.user.id and obj.added_by_id != request.user.id:
            messages.error(request, "Accès refusé.")
            return redirect("shipments_list")
    obj.is_received = not obj.is_received
    obj.received_at = timezone.now() if obj.is_received else None
    obj.save()
    messages.success(request, "Statut expédition mis à jour.")
    return redirect(request.META.get("HTTP_REFERER", "shipments_list"))

@login_required
@manager_or_vendor
def shipments_history(request):
    # Les vendeurs ne voient que leurs stats
    qs = ShipmentHistory.objects.select_related("product", "vendor").all().order_by("-created_at")
    if request.user.is_vendor() and not request.user.is_superuser:
        qs = qs.filter(vendor=request.user)

    # Analytics rapide
    total_sales_month = qs.aggregate(s=Sum("sales_month"))["s"] or 0
    total_cancellations = qs.aggregate(s=Sum("cancellations"))["s"] or 0

    paginator = Paginator(qs, 25)
    rows = paginator.get_page(request.GET.get("page"))
    return render(request, "dashboard/shipments_history.html", {
        "rows": rows,
        "total_sales_month": total_sales_month,
        "total_cancellations": total_cancellations,
    })

# -------------------------
# CASHFLOW (MANAGER)
# -------------------------
@login_required
@manager_required
def cashflow(request):
    validated_orders = Order.objects.filter(is_validated=True, is_canceled=False).select_related("product", "confirmed_by")
    total_validated = validated_orders.aggregate(s=Sum("total_price"))["s"] or 0

    expenses = Expense.objects.select_related("created_by").all()
    total_expenses = expenses.aggregate(s=Sum("amount"))["s"] or 0

    cash = int(total_validated) - int(total_expenses)

    return render(request, "dashboard/cashflow.html", {
        "validated_orders": validated_orders[:300],  # limite visuelle, tu peux paginer si tu veux
        "expenses": expenses[:300],
        "total_validated": total_validated,
        "total_expenses": total_expenses,
        "cash": cash,
    })

# -------------------------
# CONFIRMATIONS (MANAGER)
# -------------------------
@login_required
@manager_required
def confirmations(request):
    total_confirmations = Order.objects.filter(is_confirmed=True, is_canceled=False).count()
    total_validations = Order.objects.filter(is_validated=True, is_canceled=False).count()
    total_pending = Order.objects.filter(is_confirmed=False, is_canceled=False).count()

    by_callcenter = (
        Order.objects.filter(is_confirmed=True, is_canceled=False, confirmed_by__role=User.Role.CALLCENTER)
        .values("confirmed_by__username")
        .annotate(cnt=Count("id"))
        .order_by("-cnt")
    )

    by_manager_validations = (
        Order.objects.filter(is_validated=True, is_canceled=False, validated_by__role=User.Role.MANAGER)
        .values("validated_by__username")
        .annotate(cnt=Count("id"))
        .order_by("-cnt")
    )

    return render(request, "dashboard/confirmations.html", {
        "total_confirmations": total_confirmations,
        "total_validations": total_validations,
        "total_pending": total_pending,
        "by_callcenter": by_callcenter,
        "by_manager_validations": by_manager_validations,
    })

# -------------------------
# ANALYTICS (MANAGER)
# -------------------------
@login_required
@manager_required
def analytics(request):
    # Série mensuelle simple sur 12 mois (SQLite ok)
    # On utilise created_at__month / __year
    year = int(request.GET.get("year") or timezone.now().year)

    def monthly_counts(qs):
        data = [0]*12
        rows = qs.filter(created_at__year=year).values("created_at__month").annotate(cnt=Count("id"))
        for r in rows:
            data[int(r["created_at__month"])-1] = int(r["cnt"])
        return data

    def monthly_sums(qs, field):
        data = [0]*12
        rows = qs.filter(spent_at__year=year).values("spent_at__month").annotate(s=Sum(field))
        for r in rows:
            data[int(r["spent_at__month"])-1] = int(r["s"] or 0)
        return data
    

    def monthly_sums_n(qs, field):
        data = [0]*12
        rows = qs.filter(created_at__year=year).values("created_at__month").annotate(s=Sum(field))
        for r in rows:
            data[int(r["created_at__month"])-1] = int(r["s"] or 0)
        return data

    orders_all = Order.objects.filter(is_canceled=False)
    orders_validated = Order.objects.filter(is_validated=True, is_canceled=False)
    orders_canceled = Order.objects.filter(is_canceled=True)
    orders_pending = Order.objects.filter(is_confirmed=False, is_canceled=False)

    expenses = Expense.objects.all()
    shipments = Shipment.objects.filter(is_canceled=False)

    chart = {
        "labels": ["Jan","Fév","Mar","Avr","Mai","Jun","Jul","Aoû","Sep","Oct","Nov","Déc"],
        "orders": monthly_counts(orders_all),
        "validated": monthly_counts(orders_validated),
        "canceled": monthly_counts(orders_canceled),
        "pending": monthly_counts(orders_pending),
        "expenses": monthly_sums(expenses, "amount"),
        "cashin": monthly_sums_n(orders_validated, "total_price"),
        "shipments": monthly_counts(shipments),
    }

    return render(request, "dashboard/analytics.html", {"chart": chart, "year": year})
