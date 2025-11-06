import logging
from djoser.serializers import UserCreateSerializer as BaseUserCreateSerializer
from djoser.serializers import UserSerializer as BaseUserSerializer
from rest_framework import serializers
from core.models import Customer

logger = logging.getLogger(__name__)


class UserSerializer(BaseUserSerializer):
    """Serializer for CustomUser model - extends Djoser's UserSerializer"""

    customer = serializers.SerializerMethodField()
    full_name = serializers.SerializerMethodField()
    is_staff = serializers.BooleanField(read_only=True)
    is_superuser = serializers.BooleanField(read_only=True)

    class Meta(BaseUserSerializer.Meta):
        fields = BaseUserSerializer.Meta.fields + (
            "customer",
            "full_name",
            "is_staff",
            "is_superuser",
        )

    def get_customer(self, obj):
        """Get customer profile if exists"""
        try:
            customer = obj.customer
            return {
                "id": customer.id,
                "first_name": customer.first_name,
                "last_name": customer.last_name,
                "phone": customer.phone,
                "address": customer.address,
                "city": customer.city,
                "state": customer.state,
                "zip_code": customer.zip_code,
                "country": customer.country,
            }
        except Customer.DoesNotExist:
            return None

    def get_full_name(self, obj):
        """Get full name from user or customer profile"""
        if obj.first_name and obj.last_name:
            return f"{obj.first_name} {obj.last_name}"
        try:
            customer = obj.customer
            if customer.first_name and customer.last_name:
                return f"{customer.first_name} {customer.last_name}"
        except Customer.DoesNotExist:
            pass
        return obj.email


class UserCreateSerializer(BaseUserCreateSerializer):
    """Serializer for user registration - extends Djoser's UserCreateSerializer"""

    email = serializers.EmailField(required=True, allow_blank=False)
    password = serializers.CharField(
        required=True, write_only=True, allow_blank=False
    )
    first_name = serializers.CharField(
        required=True, allow_blank=False, max_length=150
    )
    last_name = serializers.CharField(
        required=True, allow_blank=False, max_length=150
    )
    username = serializers.CharField(
        required=True, allow_blank=False, max_length=150
    )

    class Meta(BaseUserCreateSerializer.Meta):
        fields = BaseUserCreateSerializer.Meta.fields + (
            "email",
            "password",
            "first_name",
            "last_name",
            "username",
        )

    def validate_email(self, value):
        """Validate email"""
        if not value or not value.strip():
            raise serializers.ValidationError("Email is required.")
        return value.strip().lower()

    def validate_password(self, value):
        """Validate password"""
        if not value or len(value) < 6:
            raise serializers.ValidationError(
                "Password must be at least 6 characters long."
            )
        return value

    def validate_first_name(self, value):
        """Validate first name"""
        if not value or len(value.strip()) < 2:
            raise serializers.ValidationError(
                "First name must be at least 2 characters long."
            )
        return value.strip()

    def validate_last_name(self, value):
        """Validate last name"""
        if not value or len(value.strip()) < 2:
            raise serializers.ValidationError(
                "Last name must be at least 2 characters long."
            )
        return value.strip()

    def validate_username(self, value):
        """Validate username"""
        if not value or len(value.strip()) < 3:
            raise serializers.ValidationError(
                "Username must be at least 3 characters long."
            )
        return value.strip()

    def create(self, validated_data):
        """Create a new user using the custom manager"""
        from user.models import CustomUser
        
        # Extract password, email, and username
        password = validated_data.pop("password")
        email = validated_data.pop("email")
        username = validated_data.pop("username", None)
        
        # Use the custom manager's create_user method which expects email as first arg
        user = CustomUser.objects.create_user(
            email=email,
            password=password,
            username=username,
            **validated_data
        )
        
        logger.info(f"User created via serializer: {email}")
        return user
