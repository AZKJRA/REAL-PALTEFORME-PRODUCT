from django.urls import path
from . import views

urlpatterns = [
    # Public
    path("", views.product_list, name="product_list"),
    path("produit/<int:pk>/", views.product_detail, name="product_detail"),
    path("produit/<int:pk>/commander/", views.place_order, name="place_order"),

    # Auth
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),

    # Dashboard
    path("dashboard/", views.dashboard, name="dashboard"),

    # Produits (admin)
    path("dashboard/produits/", views.products_admin_list, name="products_admin_list"),
    path("dashboard/produits/ajouter/", views.product_create, name="product_create"),
    path("dashboard/produits/<int:pk>/modifier/", views.product_update, name="product_update"),
    path("dashboard/produits/<int:pk>/supprimer/", views.product_delete, name="product_delete"),

    # Commandes
    path("dashboard/commandes/", views.orders_all, name="orders_all"),
    path("dashboard/commandes/filtre/<str:filter_name>/", views.orders_filtered, name="orders_filtered"),
    path("dashboard/commandes/<int:pk>/", views.order_detail, name="order_detail"),
    path("dashboard/commandes/<int:pk>/confirmer/", views.order_confirm, name="order_confirm"),
    path("dashboard/commandes/<int:pk>/valider/", views.order_validate, name="order_validate"),
    path("dashboard/commandes/<int:pk>/livrer/", views.order_deliver, name="order_deliver"),
    path("dashboard/commandes/<int:pk>/annuler/", views.order_cancel, name="order_cancel"),

    # Dépenses
    path("dashboard/depenses/", views.expenses_list, name="expenses_list"),
    path("dashboard/depenses/ajouter/", views.expense_create, name="expense_create"),
    path("dashboard/depenses/<int:pk>/modifier/", views.expense_update, name="expense_update"),
    path("dashboard/depenses/<int:pk>/supprimer/", views.expense_delete, name="expense_delete"),

    # Expéditions
    path("dashboard/expeditions/", views.shipments_list, name="shipments_list"),
    path("dashboard/expeditions/ajouter/", views.shipment_create, name="shipment_create"),
    path("dashboard/expeditions/<int:pk>/modifier/", views.shipment_update, name="shipment_update"),
    path("dashboard/expeditions/<int:pk>/supprimer/", views.shipment_delete, name="shipment_delete"),
    path("dashboard/expeditions/<int:pk>/recu/", views.shipment_toggle_received, name="shipment_toggle_received"),
    path("dashboard/expeditions/historique/", views.shipments_history, name="shipments_history"),

    # Cashflow + confirmations + analytics
    path("dashboard/cashflow/", views.cashflow, name="cashflow"),
    path("dashboard/confirmations/", views.confirmations, name="confirmations"),
    path("dashboard/analytics/", views.analytics, name="analytics"),
]
