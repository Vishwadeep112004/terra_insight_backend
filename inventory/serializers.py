"""
inventory/serializers.py
------------------------
All validation logic lives here — never in views.
Follows DRF best practices with custom field-level and object-level validation.
"""

import re
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework.validators import UniqueTogetherValidator

from .models import StockEntry, Category, Region, Unit, Status






class RegisterSerializer(serializers.ModelSerializer):
    """
    User registration serializer.
    Validates password strength and uniqueness of username/email.
    """

    password  = serializers.CharField(write_only=True, required=True, min_length=8)
    password2 = serializers.CharField(write_only=True, required=True, label='Confirm Password')
    email     = serializers.EmailField(required=True)

    class Meta:
        model  = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'password', 'password2']

    def validate_email(self, value: str) -> str:
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError('A user with this email already exists.')
        return value.lower()

    def validate_password(self, value: str) -> str:
        validate_password(value)
        return value

    def validate(self, attrs: dict) -> dict:
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError({'password2': 'Passwords do not match.'})
        return attrs

    def create(self, validated_data: dict) -> User:
        validated_data.pop('password2')
        password = validated_data.pop('password')
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user


class UserProfileSerializer(serializers.ModelSerializer):
    """Read-only profile serializer."""

    class Meta:
        model  = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'date_joined', 'is_staff']
        read_only_fields = fields






class StockEntrySerializer(serializers.ModelSerializer):
    """
    Full serializer for creating and reading StockEntry records.

    Validation rules enforced here:
    - warehouse_id: 2–20 chars, uppercase letters/digits/hyphens
    - week_number : 1–52
    - quantity    : >= 0
    - target      : > 0
    - Unique constraint: (warehouse_id, category, item_name, week_number)
    """

    class Meta:
        model  = StockEntry
        fields = [
            'id', 'warehouse_id', 'category', 'item_name', 'region',
            'week_number', 'quantity', 'target', 'unit', 'status',
            'recorded_by', 'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

        validators = [
            UniqueTogetherValidator(
                queryset=StockEntry.objects.all(),
                fields=['warehouse_id', 'category', 'item_name', 'week_number'],
                message='A stock entry for this warehouse, category, item, and week already exists.',
            )
        ]



    def validate_warehouse_id(self, value: str) -> str:
        if len(value) < 2 or len(value) > 20:
            raise serializers.ValidationError('warehouse_id must be between 2 and 20 characters.')
        pattern = re.compile(r'^[A-Z0-9\-]+$')
        if not pattern.match(value):
            raise serializers.ValidationError(
                'warehouse_id may only contain uppercase letters, numbers, and hyphens.'
            )
        return value

    def validate_week_number(self, value: int) -> int:
        if value < 1 or value > 52:
            raise serializers.ValidationError('must be between 1 and 52')
        return value

    def validate_quantity(self, value: int) -> int:
        if value < 0:
            raise serializers.ValidationError('quantity must be >= 0')
        return value

    def validate_target(self, value: int) -> int:
        if value <= 0:
            raise serializers.ValidationError('target must be > 0')
        return value

    def validate_category(self, value: str) -> str:
        valid = [c[0] for c in Category.choices]
        if value not in valid:
            raise serializers.ValidationError(
                f'Invalid category. Choose from: {", ".join(valid)}'
            )
        return value

    def validate_region(self, value: str) -> str:
        valid = [r[0] for r in Region.choices]
        if value not in valid:
            raise serializers.ValidationError(
                f'Invalid region. Choose from: {", ".join(valid)}'
            )
        return value

    def validate_unit(self, value: str) -> str:
        valid = [u[0] for u in Unit.choices]
        if value not in valid:
            raise serializers.ValidationError(
                f'Invalid unit. Choose from: {", ".join(valid)}'
            )
        return value

    def validate_status(self, value: str) -> str:
        valid = [s[0] for s in Status.choices]
        if value not in valid:
            raise serializers.ValidationError(
                f'Invalid status. Choose from: {", ".join(valid)}'
            )
        return value


class StockEntryListSerializer(serializers.ModelSerializer):
    """
    Lightweight serializer for list views.
    Returns a compact representation suitable for the inventory grid.
    """

    fulfilment_pct = serializers.SerializerMethodField()

    class Meta:
        model  = StockEntry
        fields = [
            'id', 'warehouse_id', 'category', 'item_name', 'region',
            'week_number', 'quantity', 'target', 'unit', 'status',
            'recorded_by', 'fulfilment_pct', 'created_at', 'updated_at',
        ]

    def get_fulfilment_pct(self, obj: StockEntry) -> float:
        """Percentage of target quantity fulfilled."""
        if obj.target == 0:
            return 0.0
        return round((obj.quantity / obj.target) * 100, 2)






class SummarySerializer(serializers.Serializer):
    """
    Serializes a single category-week aggregation row.
    Used by GET /api/summary/.
    """
    category        = serializers.CharField()
    week_number     = serializers.IntegerField()
    total_quantity  = serializers.IntegerField()
    entry_count     = serializers.IntegerField()


class DashboardStatsSerializer(serializers.Serializer):
    """
    High-level KPI stats for the dashboard overview card.
    Used by GET /api/dashboard/stats/.
    """
    total_items        = serializers.IntegerField()
    active_items       = serializers.IntegerField()
    paused_items       = serializers.IntegerField()
    discontinued_items = serializers.IntegerField()
    total_quantity     = serializers.IntegerField()
    categories_count   = serializers.IntegerField()


class WeeklyTrendSerializer(serializers.Serializer):
    """
    Serializes a weekly quantity trend data point.
    Used by GET /api/dashboard/trends/.
    """
    week_number    = serializers.IntegerField()
    total_quantity = serializers.IntegerField()
    entry_count    = serializers.IntegerField()
