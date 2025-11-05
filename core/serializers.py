import logging
from rest_framework import serializers
from django.contrib.auth import get_user_model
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

User = get_user_model()
logger = logging.getLogger(__name__)


class CustomerSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source="user.email", read_only=True)
    addresses = serializers.SerializerMethodField()

    class Meta:
        model = Customer
        fields = [
            "id",
            "user",
            "email",
            "first_name",
            "last_name",
            "phone",
            "address",
            "city",
            "state",
            "zip_code",
            "country",
            "addresses",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "user", "created_at", "updated_at"]

    def get_addresses(self, obj):
        addresses = Address.objects.filter(user=obj.user)
        return AddressSerializer(addresses, many=True).data


class CollectionSerializer(serializers.ModelSerializer):
    products_count = serializers.IntegerField(source="products.count", read_only=True)

    class Meta:
        model = Collection
        fields = [
            "id",
            "name",
            "description",
            "slug",
            "image",
            "is_active",
            "products_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "slug", "created_at", "updated_at"]


class ProductImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductImage
        fields = [
            "id",
            "product",
            "image",
            "alt_text",
            "is_primary",
            "order",
            "created_at",
        ]
        read_only_fields = ["id", "product", "created_at"]


class ProductReviewSerializer(serializers.ModelSerializer):
    user_email = serializers.EmailField(source="user.email", read_only=True)
    user_name = serializers.SerializerMethodField()

    class Meta:
        model = ProductReview
        fields = [
            "id",
            "product",
            "user",
            "user_email",
            "user_name",
            "rating",
            "title",
            "comment",
            "is_approved",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "user", "created_at", "updated_at"]

    def get_user_name(self, obj):
        if obj.user.customer:
            return (
                f"{obj.user.customer.first_name} {obj.user.customer.last_name}".strip()
                or obj.user.email
            )
        return obj.user.email


class ProductSerializer(serializers.ModelSerializer):
    created_by_email = serializers.EmailField(source="created_by.email", read_only=True)
    collection = CollectionSerializer(read_only=True)
    collection_id = serializers.IntegerField(
        write_only=True, required=False, allow_null=True
    )
    product_images = ProductImageSerializer(many=True, read_only=True)
    product_reviews = ProductReviewSerializer(many=True, read_only=True)
    average_rating = serializers.DecimalField(
        max_digits=3, decimal_places=2, read_only=True
    )
    reviews_count = serializers.IntegerField(
        source="product_reviews.count", read_only=True
    )

    class Meta:
        model = Product
        fields = [
            "id",
            "name",
            "description",
            "price",
            "image",
            "stock",
            "collection",
            "collection_id",
            "created_by",
            "created_by_email",
            "product_images",
            "product_reviews",
            "average_rating",
            "reviews_count",
            "created_at",
            "updated_at",
            "is_active",
        ]
        read_only_fields = ["id", "created_by", "created_at", "updated_at"]

    def validate_collection_id(self, value):
        if value is not None:
            from core.models import Collection

            try:
                Collection.objects.get(id=value, is_active=True)
            except Collection.DoesNotExist:
                raise serializers.ValidationError("Collection not found or inactive")
        return value

    def create(self, validated_data):
        collection_id = validated_data.pop("collection_id", None)
        product = Product.objects.create(**validated_data)
        if collection_id:
            from core.models import Collection

            try:
                collection = Collection.objects.get(id=collection_id)
                product.collection = collection
                product.save()
            except Collection.DoesNotExist:
                pass
        return product

    def update(self, instance, validated_data):
        collection_id = validated_data.pop("collection_id", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        if collection_id is not None:
            from core.models import Collection

            if collection_id:
                try:
                    collection = Collection.objects.get(id=collection_id)
                    instance.collection = collection
                except Collection.DoesNotExist:
                    instance.collection = None
            else:
                instance.collection = None

        instance.save()
        return instance


class AddressSerializer(serializers.ModelSerializer):
    class Meta:
        model = Address
        fields = [
            "id",
            "user",
            "address_type",
            "first_name",
            "last_name",
            "phone",
            "address_line_1",
            "address_line_2",
            "city",
            "state",
            "zip_code",
            "country",
            "is_default",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "user", "created_at", "updated_at"]


class CartItemSerializer(serializers.ModelSerializer):
    product = ProductSerializer(read_only=True)
    product_id = serializers.IntegerField(write_only=True)
    subtotal = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model = CartItem
        fields = [
            "id",
            "cart",
            "product",
            "product_id",
            "quantity",
            "subtotal",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "cart", "created_at", "updated_at"]

    def validate_product_id(self, value):
        try:
            Product.objects.get(id=value, is_active=True)
        except Product.DoesNotExist:
            raise serializers.ValidationError("Product not found or inactive")
        return value


class CartSerializer(serializers.ModelSerializer):
    cart_items = CartItemSerializer(many=True, read_only=True)
    total = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model = Cart
        fields = [
            "id",
            "user",
            "session_key",
            "cart_items",
            "total",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "user", "created_at", "updated_at"]


class OrderItemSerializer(serializers.ModelSerializer):
    product = ProductSerializer(read_only=True)

    class Meta:
        model = OrderItem
        fields = ["id", "order", "product", "quantity", "price", "subtotal"]
        read_only_fields = ["id", "order"]


class OrderSerializer(serializers.ModelSerializer):
    order_items = OrderItemSerializer(many=True, read_only=True)
    user_email = serializers.EmailField(source="user.email", read_only=True)

    class Meta:
        model = Order
        fields = [
            "id",
            "user",
            "user_email",
            "order_number",
            "status",
            "total",
            "shipping_address",
            "order_items",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "user", "order_number", "created_at", "updated_at"]
