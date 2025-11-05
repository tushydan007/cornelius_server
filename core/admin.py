from django.contrib import admin
from core.models import (
    Product,
    Cart,
    CartItem,
    Order,
    OrderItem,
    Customer,
    Collection,
    ProductImage,
    ProductReview,
    Address,
)


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = [
        "user",
        "first_name",
        "last_name",
        "email",
        "phone",
        "city",
        "country",
    ]
    list_filter = ["country", "city"]
    search_fields = ["user__email", "first_name", "last_name", "phone"]
    readonly_fields = ["created_at", "updated_at"]

    def email(self, obj):
        return obj.user.email

    email.short_description = "Email"


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ["name", "price", "stock", "created_by", "is_active", "created_at"]
    list_filter = ["is_active", "created_at"]
    search_fields = ["name", "description"]
    readonly_fields = ["created_at", "updated_at"]


@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ["id", "user", "session_key", "total", "created_at"]
    list_filter = ["created_at"]
    search_fields = ["user__email", "session_key"]
    readonly_fields = ["created_at", "updated_at"]


@admin.register(CartItem)
class CartItemAdmin(admin.ModelAdmin):
    list_display = ["id", "cart", "product", "quantity", "subtotal"]
    list_filter = ["created_at"]
    search_fields = ["product__name"]


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ["order_number", "user", "status", "total", "created_at"]
    list_filter = ["status", "created_at"]
    search_fields = ["order_number", "user__email"]
    readonly_fields = ["order_number", "created_at", "updated_at"]


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ["id", "order", "product", "quantity", "price", "subtotal"]
    list_filter = ["order__status"]
    search_fields = ["order__order_number", "product__name"]


@admin.register(Collection)
class CollectionAdmin(admin.ModelAdmin):
    list_display = ["name", "slug", "is_active", "products_count", "created_at"]
    list_filter = ["is_active", "created_at"]
    search_fields = ["name", "description"]
    prepopulated_fields = {"slug": ("name",)}
    readonly_fields = ["created_at", "updated_at"]

    def products_count(self, obj):
        return obj.products.count()

    products_count.short_description = "Products Count"


@admin.register(ProductImage)
class ProductImageAdmin(admin.ModelAdmin):
    list_display = ["id", "product", "is_primary", "order", "created_at"]
    list_filter = ["is_primary", "created_at"]
    search_fields = ["product__name", "alt_text"]
    readonly_fields = ["created_at"]


@admin.register(ProductReview)
class ProductReviewAdmin(admin.ModelAdmin):
    list_display = [
        "id",
        "product",
        "user",
        "rating",
        "title",
        "is_approved",
        "created_at",
    ]
    list_filter = ["rating", "is_approved", "created_at"]
    search_fields = ["product__name", "user__email", "title", "comment"]
    readonly_fields = ["created_at", "updated_at"]


@admin.register(Address)
class AddressAdmin(admin.ModelAdmin):
    list_display = [
        "id",
        "user",
        "first_name",
        "last_name",
        "city",
        "state",
        "address_type",
        "is_default",
        "created_at",
    ]
    list_filter = ["address_type", "is_default", "country", "state", "created_at"]
    search_fields = [
        "user__email",
        "first_name",
        "last_name",
        "city",
        "state",
        "zip_code",
    ]
    readonly_fields = ["created_at", "updated_at"]
