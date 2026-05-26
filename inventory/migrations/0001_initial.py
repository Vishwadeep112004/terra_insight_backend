

import inventory.models
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
    ]

    operations = [
        migrations.CreateModel(
            name='StockEntry',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('warehouse_id', models.CharField(help_text='2–20 chars. Uppercase letters, numbers, hyphens only. E.g. WH-NORTH', max_length=20, validators=[inventory.models.validate_warehouse_id])),
                ('category', models.CharField(choices=[('Electronics', 'Electronics'), ('Textiles', 'Textiles'), ('Chemicals', 'Chemicals'), ('Furniture', 'Furniture'), ('Pharma', 'Pharma')], max_length=20)),
                ('item_name', models.CharField(max_length=100)),
                ('region', models.CharField(choices=[('North', 'North'), ('South', 'South'), ('East', 'East'), ('West', 'West')], max_length=10)),
                ('week_number', models.PositiveSmallIntegerField(help_text='ISO week number: 1–52')),
                ('quantity', models.PositiveIntegerField(default=0, help_text='Current stock quantity (>= 0)')),
                ('target', models.PositiveIntegerField(help_text='Target stock quantity (> 0)')),
                ('unit', models.CharField(choices=[('units', 'units'), ('kg', 'kg'), ('litres', 'litres')], default='units', max_length=10)),
                ('status', models.CharField(choices=[('active', 'Active'), ('paused', 'Paused'), ('discontinued', 'Discontinued')], default='active', max_length=15)),
                ('recorded_by', models.CharField(help_text='Name or ID of the person who recorded this entry', max_length=80)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'verbose_name': 'Stock Entry',
                'verbose_name_plural': 'Stock Entries',
                'db_table': 'stock_entries',
                'ordering': ['-created_at'],
                'constraints': [models.UniqueConstraint(fields=('warehouse_id', 'category', 'item_name', 'week_number'), name='unique_stock_entry_per_week')],
            },
        ),
    ]
