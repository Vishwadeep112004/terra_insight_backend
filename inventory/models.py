"""
inventory/models.py
-------------------
Core data model for the PortPulse Inventory Dashboard.
"""

import re
from django.db import models
from django.core.exceptions import ValidationError






class Category(models.TextChoices):
    ELECTRONICS = 'Electronics', 'Electronics'
    TEXTILES    = 'Textiles',    'Textiles'
    CHEMICALS   = 'Chemicals',   'Chemicals'
    FURNITURE   = 'Furniture',   'Furniture'
    PHARMA      = 'Pharma',      'Pharma'


class Region(models.TextChoices):
    NORTH = 'North', 'North'
    SOUTH = 'South', 'South'
    EAST  = 'East',  'East'
    WEST  = 'West',  'West'


class Unit(models.TextChoices):
    UNITS  = 'units',  'units'
    KG     = 'kg',     'kg'
    LITRES = 'litres', 'litres'


class Status(models.TextChoices):
    ACTIVE       = 'active',       'Active'
    PAUSED       = 'paused',       'Paused'
    DISCONTINUED = 'discontinued', 'Discontinued'






def validate_warehouse_id(value: str) -> None:
    """Warehouse ID must be uppercase letters, digits, and hyphens only."""
    pattern = re.compile(r'^[A-Z0-9\-]+$')
    if not pattern.match(value):
        raise ValidationError(
            'warehouse_id may only contain uppercase letters, numbers, and hyphens.'
        )






class StockEntry(models.Model):
    """
    Represents a single weekly stock record for a warehouse item.

    Unique together: (warehouse_id, category, item_name, week_number)
    — prevents duplicate weekly entries for the same item.
    """

    warehouse_id = models.CharField(
        max_length=20,
        validators=[validate_warehouse_id],
        help_text='2–20 chars. Uppercase letters, numbers, hyphens only. E.g. WH-NORTH',
    )
    category = models.CharField(
        max_length=20,
        choices=Category.choices,
    )
    item_name = models.CharField(
        max_length=100,
    )
    region = models.CharField(
        max_length=10,
        choices=Region.choices,
    )
    week_number = models.PositiveSmallIntegerField(
        help_text='ISO week number: 1–52',
    )
    quantity = models.PositiveIntegerField(
        default=0,
        help_text='Current stock quantity (>= 0)',
    )
    target = models.PositiveIntegerField(
        help_text='Target stock quantity (> 0)',
    )
    unit = models.CharField(
        max_length=10,
        choices=Unit.choices,
        default=Unit.UNITS,
    )
    status = models.CharField(
        max_length=15,
        choices=Status.choices,
        default=Status.ACTIVE,
    )
    recorded_by = models.CharField(
        max_length=80,
        help_text='Name or ID of the person who recorded this entry',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'stock_entries'
        ordering = ['-created_at']
        verbose_name = 'Stock Entry'
        verbose_name_plural = 'Stock Entries'
        constraints = [
            models.UniqueConstraint(
                fields=['warehouse_id', 'category', 'item_name', 'week_number'],
                name='unique_stock_entry_per_week',
            )
        ]

    def __str__(self) -> str:
        return f'[{self.warehouse_id}] {self.item_name} ({self.category}) — Week {self.week_number}'
