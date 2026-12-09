from django.urls import path
from .views import MyOrdersView, OrderDetailView, OrderListCreateView

urlpatterns = [
    path("api/orders/me/", MyOrdersView.as_view()),
    path("api/orders/", OrderListCreateView.as_view()),
    path("api/orders/<int:pk>/", OrderDetailView.as_view()),
]
