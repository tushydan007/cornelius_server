from django.urls import path, include
from rest_framework.routers import DefaultRouter
from core.views import (
    ProductViewSet,
    CartViewSet,
    OrderViewSet,
    CollectionViewSet,
    AddressViewSet,
    AdminStatsViewSet,
)

router = DefaultRouter()
router.register("products", ProductViewSet, basename="product")
router.register("carts", CartViewSet, basename="cart")
router.register("orders", OrderViewSet, basename="order")
router.register("collections", CollectionViewSet, basename="collection")
router.register("addresses", AddressViewSet, basename="address")
router.register("admin/stats", AdminStatsViewSet, basename="admin-stats")

urlpatterns = [
    path("", include(router.urls)),
]
