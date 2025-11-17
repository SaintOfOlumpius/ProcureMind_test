from django.contrib import admin
from .models import Supplier, SpendRecord, RiskPrediction


# ============================================================
# Supplier Admin Configuration
# ------------------------------------------------------------
# Customizes how Supplier objects appear in Django Admin.
# Provides quick filtering, searchability, and audit-safe read-only fields.
# ============================================================
@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):

    # Columns displayed in the admin list view (improves at-a-glance visibility)
    list_display = ['name', 'code', 'country', 'category', 'created_at']

    # Sidebar filters for efficient data segmentation
    list_filter = ['country', 'category', 'created_at']

    # Enables searching by common identifiers across suppliers
    search_fields = ['name', 'code', 'country']

    # Prevent modification of system-generated timestamps
    readonly_fields = ['created_at', 'updated_at']



# ============================================================
# SpendRecord Admin Configuration
# ------------------------------------------------------------
# Controls how transactional spend data is presented.
# Includes date hierarchy for fast navigation and filtering across periods.
# ============================================================
@admin.register(SpendRecord)
class SpendRecordAdmin(admin.ModelAdmin):

    list_display = ['supplier', 'amount', 'currency', 'date', 'category']

    # Useful filters for financial/transaction views
    list_filter = ['currency', 'category', 'date', 'created_at']

    # Search across supplier name, descriptions, and categories
    search_fields = ['supplier__name', 'description', 'category']

    # Adds a monthly/yearly drill-down navigation bar for spend records
    date_hierarchy = 'date'

    # Created timestamp should never be edited manually
    readonly_fields = ['created_at']



# ============================================================
# RiskPrediction Admin Configuration
# ------------------------------------------------------------
# Displays AI-generated supplier risk predictions.
# Admin users can inspect risk outputs, model versions, and historical predictions.
# ============================================================
@admin.register(RiskPrediction)
class RiskPredictionAdmin(admin.ModelAdmin):

    list_display = [
        'supplier', 'risk_level', 'risk_score',
        'prediction_date', 'model_version'
    ]

    # Filters for quick risk analysis or ML model debugging
    list_filter = ['risk_level', 'prediction_date', 'model_version']

    # Search by supplier name (F-key lookup)
    search_fields = ['supplier__name']

    # Prediction timestamp should remain immutable for audit purposes
    readonly_fields = ['prediction_date']

    # Enables chronological navigation of predictions
    date_hierarchy = 'prediction_date'
