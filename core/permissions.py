import logging
from rest_framework import permissions

logger = logging.getLogger(__name__)


class IsOwnerOrAdmin(permissions.BasePermission):
    """Permission to only allow owners or admins to access objects"""

    def has_object_permission(self, request, view, obj):
        # Admin can access everything
        if request.user.is_staff or request.user.is_superuser:
            return True

        # Check if object has a user attribute
        if hasattr(obj, "user"):
            return obj.user == request.user

        # Check if object has a created_by attribute
        if hasattr(obj, "created_by"):
            return obj.created_by == request.user

        return False


class IsProductOwnerOrAdmin(permissions.BasePermission):
    """Permission for products - all users can view, only admins can create/update/delete"""

    def has_permission(self, request, view):
        # Allow GET requests for all authenticated users
        if request.method in ["GET", "HEAD", "OPTIONS"]:
            return request.user.is_authenticated
        # Only admins can create/update/delete
        return request.user.is_authenticated and (
            request.user.is_staff or request.user.is_superuser
        )

    def has_object_permission(self, request, view, obj):
        # All authenticated users can view products
        if request.method in ["GET", "HEAD", "OPTIONS"]:
            return request.user.is_authenticated and obj.is_active
        # Only admins can modify products
        return request.user.is_staff or request.user.is_superuser


class IsCartOwnerOrAdmin(permissions.BasePermission):
    """Permission for carts - admins see all, users see only their own"""

    def has_permission(self, request, view):
        # Allow authenticated users and anonymous users with session
        return True

    def has_object_permission(self, request, view, obj):
        # Admin can access everything
        if request.user.is_authenticated and (
            request.user.is_staff or request.user.is_superuser
        ):
            return True

        # Authenticated users can access their own carts
        if request.user.is_authenticated and obj.user:
            return obj.user == request.user

        # Anonymous users can access carts with matching session key
        if not request.user.is_authenticated:
            if obj.session_key and request.session.session_key:
                return obj.session_key == request.session.session_key

        # Authenticated users can access carts without user (if they match session)
        if request.user.is_authenticated and not obj.user:
            if obj.session_key and request.session.session_key:
                return obj.session_key == request.session.session_key

        return False
