from django.urls import path
from . import views

urlpatterns = [
    # Auth APIs
    path("register", views.RegisterView.as_view(), name="register"),
    path("login", views.LoginView.as_view(), name="login"),
    path("logout", views.LogoutView.as_view(), name="logout"),
    path("profile", views.ProfileView.as_view(), name="profile"),

    # Category APIs
    path("categories", views.CategoryListCreateView.as_view(), name="categories-list-create"),
    path("categories/<str:pk>", views.CategoryDetailView.as_view(), name="categories-detail"),

    # Medicine APIs
    path("medicines", views.MedicineListCreateView.as_view(), name="medicines-list-create"),
    path("medicines/search", views.MedicineSearchView.as_view(), name="medicines-search"),
    path("medicines/category/<str:category>", views.MedicineCategoryView.as_view(), name="medicines-category"),
    path("medicines/low-stock", views.MedicineLowStockView.as_view(), name="medicines-low-stock"),
    path("medicines/<str:pk>", views.MedicineDetailView.as_view(), name="medicines-detail"),

    # Cart APIs
    path("cart", views.CartView.as_view(), name="cart"),
    path("cart/add", views.CartAddView.as_view(), name="cart-add"),
    path("cart/update", views.CartUpdateView.as_view(), name="cart-update"),
    path("cart/remove/<str:pk>", views.CartRemoveView.as_view(), name="cart-remove"),
    path("cart/clear", views.CartClearView.as_view(), name="cart-clear"),

    # Order APIs
    path("orders", views.OrderListCreateView.as_view(), name="orders-list-create"),
    path("orders/<str:pk>", views.OrderDetailView.as_view(), name="orders-detail"),

    # Dashboard APIs
    path("dashboard", views.DashboardSummaryView.as_view(), name="dashboard-summary"),
    path("dashboard/revenue", views.DashboardRevenueView.as_view(), name="dashboard-revenue"),
    path("dashboard/low-stock", views.DashboardLowStockView.as_view(), name="dashboard-low-stock"),
    path("dashboard/recent-orders", views.DashboardRecentOrdersView.as_view(), name="dashboard-recent-orders"),

    # Admin User management APIs
    path("users", views.UserListView.as_view(), name="users-list"),
    path("users/<str:pk>/status", views.UserStatusView.as_view(), name="user-status-update"),
    path("users/<str:pk>", views.UserStatusView.as_view(), name="user-delete"),
]
