import logging
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from django.db import transaction, models
from django.shortcuts import get_object_or_404
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
from core.models import (
    Product,
    Cart,
    CartItem,
    Order,
    OrderItem,
    Collection,
    ProductImage,
    ProductReview,
    Address,
)
from core.serializers import (
    ProductSerializer,
    CartSerializer,
    CartItemSerializer,
    OrderSerializer,
    OrderItemSerializer,
    CollectionSerializer,
    ProductImageSerializer,
    ProductReviewSerializer,
    AddressSerializer,
)
from core.permissions import IsProductOwnerOrAdmin, IsCartOwnerOrAdmin

logger = logging.getLogger(__name__)


class ProductViewSet(viewsets.ModelViewSet):
    """ViewSet for Product model"""

    serializer_class = ProductSerializer
    permission_classes = [IsAuthenticated, IsProductOwnerOrAdmin]

    def get_queryset(self):
        # All authenticated users can view all active products (e-commerce behavior)
        queryset = Product.objects.filter(is_active=True).select_related(
            "collection", "created_by"
        ).prefetch_related("product_images", "product_reviews")
        logger.info(f"User {self.request.user.email} accessed products")
        return queryset

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)
        logger.info(f"Product created by {self.request.user.email}")

    @action(detail=True, methods=["get", "post"], url_path="images")
    def product_images(self, request, pk=None):
        """Get or create product images"""
        product = self.get_object()

        if request.method == "GET":
            images = ProductImage.objects.filter(product=product)
            serializer = ProductImageSerializer(images, many=True)
            return Response(serializer.data)

        elif request.method == "POST":
            serializer = ProductImageSerializer(data=request.data)
            if serializer.is_valid():
                serializer.save(product=product)
                logger.info(f"Product image created for product {product.id}")
                return Response(serializer.data, status=status.HTTP_201_CREATED)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(
        detail=True,
        methods=["get", "put", "patch", "delete"],
        url_path="images/(?P<image_pk>[^/.]+)",
    )
    def product_image_detail(self, request, pk=None, image_pk=None):
        """Get, update, or delete a specific product image"""
        product = self.get_object()

        try:
            image = ProductImage.objects.get(product=product, id=image_pk)
        except ProductImage.DoesNotExist:
            return Response(
                {"error": "Product image not found"}, status=status.HTTP_404_NOT_FOUND
            )

        if request.method == "GET":
            serializer = ProductImageSerializer(image)
            return Response(serializer.data)

        elif request.method == "PUT" or request.method == "PATCH":
            serializer = ProductImageSerializer(
                image, data=request.data, partial=request.method == "PATCH"
            )
            if serializer.is_valid():
                serializer.save()
                logger.info(
                    f"Product image {image_pk} updated for product {product.id}"
                )
                return Response(serializer.data)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        elif request.method == "DELETE":
            image.delete()
            logger.info(f"Product image {image_pk} deleted from product {product.id}")
            return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["get", "post"], url_path="reviews")
    def product_reviews(self, request, pk=None):
        """Get or create product reviews"""
        product = self.get_object()

        if request.method == "GET":
            reviews = ProductReview.objects.filter(product=product, is_approved=True)
            serializer = ProductReviewSerializer(reviews, many=True)
            return Response(serializer.data)

        elif request.method == "POST":
            # Check if user already reviewed this product
            existing_review = ProductReview.objects.filter(
                product=product, user=request.user
            ).first()

            if existing_review:
                return Response(
                    {"error": "You have already reviewed this product"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            serializer = ProductReviewSerializer(data=request.data)
            if serializer.is_valid():
                serializer.save(product=product, user=request.user)
                logger.info(
                    f"Product review created for product {product.id} by {request.user.email}"
                )
                return Response(serializer.data, status=status.HTTP_201_CREATED)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(
        detail=True,
        methods=["get", "put", "patch", "delete"],
        url_path="reviews/(?P<review_pk>[^/.]+)",
    )
    def product_review_detail(self, request, pk=None, review_pk=None):
        """Get, update, or delete a specific product review"""
        product = self.get_object()

        try:
            review = ProductReview.objects.get(product=product, id=review_pk)
        except ProductReview.DoesNotExist:
            return Response(
                {"error": "Product review not found"}, status=status.HTTP_404_NOT_FOUND
            )

        # Check permission - users can only edit their own reviews
        if not (
            request.user.is_staff
            or request.user.is_superuser
            or review.user == request.user
        ):
            return Response(
                {"error": "Permission denied"}, status=status.HTTP_403_FORBIDDEN
            )

        if request.method == "GET":
            serializer = ProductReviewSerializer(review)
            return Response(serializer.data)

        elif request.method == "PUT" or request.method == "PATCH":
            serializer = ProductReviewSerializer(
                review, data=request.data, partial=request.method == "PATCH"
            )
            if serializer.is_valid():
                serializer.save()
                logger.info(
                    f"Product review {review_pk} updated for product {product.id}"
                )
                return Response(serializer.data)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        elif request.method == "DELETE":
            review.delete()
            logger.info(f"Product review {review_pk} deleted from product {product.id}")
            return Response(status=status.HTTP_204_NO_CONTENT)


class CartViewSet(viewsets.ModelViewSet):
    """ViewSet for Cart model with nested CartItem endpoints"""

    serializer_class = CartSerializer
    permission_classes = [IsCartOwnerOrAdmin]

    def get_queryset(self):
        user = self.request.user
        if user.is_authenticated:
            if user.is_staff or user.is_superuser:
                queryset = Cart.objects.all()
            else:
                # User can see their own carts or carts with their session key
                session_key = self.request.session.session_key
                queryset = Cart.objects.filter(
                    models.Q(user=user) | models.Q(session_key=session_key)
                )
        else:
            # Anonymous users can only see carts with their session key
            session_key = self.request.session.session_key
            if session_key:
                queryset = Cart.objects.filter(session_key=session_key)
            else:
                queryset = Cart.objects.none()
        return queryset

    @action(detail=False, methods=["post"])
    def create_or_get(self, request):
        """Create a new cart or get existing cart"""
        user = request.user if request.user.is_authenticated else None
        session_key = request.session.session_key

        if user:
            cart, created = Cart.objects.get_or_create(user=user)
            logger.info(
                f"Cart {'created' if created else 'retrieved'} for user {user.email}"
            )
        else:
            if not session_key:
                request.session.create()
                session_key = request.session.session_key
            cart, created = Cart.objects.get_or_create(
                session_key=session_key, defaults={"session_key": session_key}
            )
            logger.info(
                f"Cart {'created' if created else 'retrieved'} for session {session_key}"
            )

        serializer = self.get_serializer(cart)
        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )

    @action(detail=True, methods=["post"])
    def create_item(self, request, pk=None):
        """Create a cart item for a specific cart"""
        cart = self.get_object()
        serializer = CartItemSerializer(data=request.data)

        if serializer.is_valid():
            product_id = serializer.validated_data["product_id"]
            quantity = serializer.validated_data.get("quantity", 1)

            try:
                product = Product.objects.get(id=product_id, is_active=True)

                # Check stock
                if product.stock < quantity:
                    return Response(
                        {"error": "Insufficient stock"},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                # Create or update cart item
                cart_item, created = CartItem.objects.get_or_create(
                    cart=cart, product=product, defaults={"quantity": quantity}
                )

                if not created:
                    cart_item.quantity += quantity
                    if cart_item.quantity > product.stock:
                        return Response(
                            {"error": "Insufficient stock"},
                            status=status.HTTP_400_BAD_REQUEST,
                        )
                    cart_item.save()

                logger.info(
                    f"Cart item {'created' if created else 'updated'} for cart {cart.id}"
                )
                response_serializer = CartItemSerializer(cart_item)
                return Response(
                    response_serializer.data, status=status.HTTP_201_CREATED
                )

            except Product.DoesNotExist:
                return Response(
                    {"error": "Product not found"}, status=status.HTTP_404_NOT_FOUND
                )

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(
        detail=True,
        methods=["get", "put", "patch", "delete"],
        url_path="cart_item/(?P<item_pk>[^/.]+)",
    )
    def cart_item_detail(self, request, pk=None, item_pk=None):
        """Get, update, or delete a specific cart item"""
        cart = self.get_object()

        try:
            cart_item = CartItem.objects.get(cart=cart, id=item_pk)
        except CartItem.DoesNotExist:
            return Response(
                {"error": "Cart item not found"}, status=status.HTTP_404_NOT_FOUND
            )

        if request.method == "GET":
            serializer = CartItemSerializer(cart_item)
            return Response(serializer.data)

        elif request.method == "PUT" or request.method == "PATCH":
            serializer = CartItemSerializer(
                cart_item, data=request.data, partial=request.method == "PATCH"
            )
            if serializer.is_valid():
                quantity = serializer.validated_data.get("quantity")
                if quantity and quantity > cart_item.product.stock:
                    return Response(
                        {"error": "Insufficient stock"},
                        status=status.HTTP_400_BAD_REQUEST,
                    )
                serializer.save()
                logger.info(f"Cart item {item_pk} updated in cart {cart.id}")
                return Response(serializer.data)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        elif request.method == "DELETE":
            cart_item.delete()
            logger.info(f"Cart item {item_pk} deleted from cart {cart.id}")
            return Response(status=status.HTTP_204_NO_CONTENT)


class OrderViewSet(viewsets.ModelViewSet):
    """ViewSet for Order model"""

    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.is_staff or user.is_superuser:
            return Order.objects.all()
        return Order.objects.filter(user=user)

    @action(
        detail=False, methods=["post"], url_path="create-from-cart/(?P<cart_id>[^/.]+)"
    )
    def create_from_cart(self, request, cart_id=None):
        """Create order from cart and delete cart"""
        try:
            cart = Cart.objects.get(id=cart_id)

            # Check permission
            if not (
                request.user.is_staff
                or request.user.is_superuser
                or cart.user == request.user
            ):
                return Response(
                    {"error": "Permission denied"}, status=status.HTTP_403_FORBIDDEN
                )

            # Check if cart has items
            cart_items = cart.cart_items.all()
            if not cart_items.exists():
                return Response(
                    {"error": "Cart is empty"}, status=status.HTTP_400_BAD_REQUEST
                )

            # Validate stock
            for item in cart_items:
                if item.quantity > item.product.stock:
                    return Response(
                        {"error": f"Insufficient stock for {item.product.name}"},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

            with transaction.atomic():
                # Create order
                order = Order.objects.create(
                    user=request.user,
                    total=cart.total,
                    shipping_address=request.data.get("shipping_address", ""),
                )

                # Create order items and update stock
                order_items_data = []
                for item in cart_items:
                    OrderItem.objects.create(
                        order=order,
                        product=item.product,
                        quantity=item.quantity,
                        price=item.product.price,
                        subtotal=item.subtotal,
                    )
                    # Update stock
                    item.product.stock -= item.quantity
                    item.product.save()
                    order_items_data.append(
                        {
                            "product": item.product.name,
                            "quantity": item.quantity,
                            "subtotal": float(item.subtotal),
                        }
                    )

                # Delete cart and its items
                cart.delete()

                logger.info(
                    f"Order {order.order_number} created from cart {cart_id} by {request.user.email}"
                )

                # Return order with items
                serializer = self.get_serializer(order)
                return Response(serializer.data, status=status.HTTP_201_CREATED)

        except Cart.DoesNotExist:
            return Response(
                {"error": "Cart not found"}, status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            logger.error(f"Error creating order from cart: {str(e)}")
            return Response(
                {"error": "Failed to create order"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class CollectionViewSet(viewsets.ModelViewSet):
    """ViewSet for Collection model"""

    serializer_class = CollectionSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = "slug"

    def get_queryset(self):
        return Collection.objects.filter(is_active=True)

    def get_permissions(self):
        if self.action in ["create", "update", "partial_update", "destroy"]:
            return [IsAdminUser()]
        return super().get_permissions()


class AddressViewSet(viewsets.ModelViewSet):
    """ViewSet for Address model"""

    serializer_class = AddressSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.is_staff or user.is_superuser:
            return Address.objects.all()
        return Address.objects.filter(user=user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
        logger.info(f"Address created for user {self.request.user.email}")

    @action(detail=False, methods=["get"])
    def default(self, request):
        """Get default address for the user"""
        default_address = Address.objects.filter(
            user=request.user, is_default=True
        ).first()

        if default_address:
            serializer = self.get_serializer(default_address)
            return Response(serializer.data)
        return Response(
            {"error": "No default address found"}, status=status.HTTP_404_NOT_FOUND
        )


class AdminStatsViewSet(viewsets.ViewSet):
    """ViewSet for admin statistics and analytics"""

    permission_classes = [IsAuthenticated, IsAdminUser]

    @action(detail=False, methods=["get"])
    def dashboard(self, request):
        """Get dashboard statistics"""
        from django.db.models import Sum, Count
        from django.utils import timezone
        from datetime import timedelta
        from user.models import CustomUser

        # Date ranges
        today = timezone.now().date()
        last_7_days = today - timedelta(days=7)
        last_30_days = today - timedelta(days=30)
        this_month_start = today.replace(day=1)

        # Orders statistics
        total_orders = Order.objects.count()
        orders_today = Order.objects.filter(created_at__date=today).count()
        orders_this_month = Order.objects.filter(
            created_at__date__gte=this_month_start
        ).count()
        total_revenue = Order.objects.aggregate(Sum("total"))["total__sum"] or 0
        revenue_this_month = Order.objects.filter(
            created_at__date__gte=this_month_start
        ).aggregate(Sum("total"))["total__sum"] or 0

        # Orders by status
        orders_by_status = (
            Order.objects.values("status")
            .annotate(count=Count("id"))
            .order_by("status")
        )

        # Recent orders (last 7 days)
        recent_orders = (
            Order.objects.filter(created_at__date__gte=last_7_days)
            .values("created_at__date")
            .annotate(count=Count("id"), revenue=Sum("total"))
            .order_by("created_at__date")
        )

        # Users statistics
        total_users = CustomUser.objects.count()
        users_today = CustomUser.objects.filter(date_joined__date=today).count()
        users_this_month = CustomUser.objects.filter(
            date_joined__date__gte=this_month_start
        ).count()
        active_users = CustomUser.objects.filter(is_active=True).count()

        # Products statistics
        total_products = Product.objects.count()
        active_products = Product.objects.filter(is_active=True).count()
        low_stock_products = Product.objects.filter(stock__lt=10, stock__gt=0).count()
        out_of_stock = Product.objects.filter(stock=0).count()

        # Top selling products (by order items)
        top_products = (
            OrderItem.objects.values("product__name", "product__id")
            .annotate(
                total_sold=Sum("quantity"), total_revenue=Sum("subtotal")
            )
            .order_by("-total_sold")[:10]
        )

        return Response(
            {
                "orders": {
                    "total": total_orders,
                    "today": orders_today,
                    "this_month": orders_this_month,
                    "by_status": list(orders_by_status),
                    "recent": list(recent_orders),
                },
                "revenue": {
                    "total": float(total_revenue),
                    "this_month": float(revenue_this_month),
                },
                "users": {
                    "total": total_users,
                    "today": users_today,
                    "this_month": users_this_month,
                    "active": active_users,
                },
                "products": {
                    "total": total_products,
                    "active": active_products,
                    "low_stock": low_stock_products,
                    "out_of_stock": out_of_stock,
                },
                "top_products": list(top_products),
            }
        )
