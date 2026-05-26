"""
inventory/permissions.py
------------------------
Custom DRF permission classes for PortPulse.
"""

from rest_framework.permissions import BasePermission, IsAuthenticated, SAFE_METHODS


class IsAuthenticatedOrReadOnly(BasePermission):
    """
    Allow unauthenticated users to perform GET requests.
    All write operations require authentication.
    """

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_authenticated)


class IsOwnerOrAdmin(BasePermission):
    """
    Allow access only to the record owner or an admin user.
    Used for profile-level protection.
    """

    def has_object_permission(self, request, view, obj):
        if request.user and request.user.is_staff:
            return True
        return obj == request.user
