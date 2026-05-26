"""
inventory/admin.py
------------------
Admin panel registration for StockEntry.
Includes search, filters, ordering, and display customizations.
"""

from django.contrib import admin
from .models import StockEntry


@admin.register(StockEntry)
class StockEntryAdmin(admin.ModelAdmin):

    list_display = [
        'id',
        'warehouse_id',
        'item_name',
        'category',
        'region',
        'week_number',
        'quantity',
        'target',
        'unit',
        'status',
        'recorded_by',
        'created_at',
    ]


    search_fields = [
        'warehouse_id',
        'item_name',
        'recorded_by',
        'category',
        'region',
    ]


    list_filter = [
        'category',
        'region',
        'status',
        'unit',
        'week_number',
    ]


    ordering = ['-created_at']


    readonly_fields = ['created_at', 'updated_at']


    fieldsets = (
        ('Identification', {
            'fields': ('warehouse_id', 'item_name', 'category', 'region'),
        }),
        ('Weekly Stock Data', {
            'fields': ('week_number', 'quantity', 'target', 'unit'),
        }),
        ('Status & Metadata', {
            'fields': ('status', 'recorded_by'),
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )


    list_per_page = 50
