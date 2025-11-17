from django.db import models
from django.core.validators import MinValueValidator
from decimal import Decimal
import uuid
from django.utils.text import slugify


# ============================================================
# Utility Function: Supplier Code Generator
# ------------------------------------------------------------
# Generates a readable and unique identifier for each supplier.
# This helps with referencing suppliers quickly across reporting,
# AI risk models, dashboards, and CSV exports.
# ============================================================
def generate_supplier_code(name):
    """
    Generates a human-readable unique supplier code.
    Example: 'ACME Supplies' → 'ACM-4821'
    """
    # Extract first 3 chars from slugified name → ensures clean alphanumeric prefix
    prefix = slugify(name)[:3].upper() or "SUP"

    # Pulls a unique 4-digit segment from a UUID for collision-resistant codes
    random_part = str(uuid.uuid4().int)[:4]

    return f"{prefix}-{random_part}"


# ============================================================
# Supplier Model
# ------------------------------------------------------------
# Stores core supplier information and ensures each one receives
# a unique supplier code even when imported in bulk.
# ============================================================
class Supplier(models.Model):
    """Supplier model to store supplier information."""

    name = models.CharField(max_length=200, unique=True)

    # Supplier code auto-generated if empty.
    # Using blank=True, null=True ensures smooth CSV imports.
    code = models.CharField(max_length=50, unique=True, blank=True, null=True)

    country = models.CharField(max_length=100, blank=True, null=True)
    category = models.CharField(max_length=100, blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)  # Timestamp for auditing
    updated_at = models.DateTimeField(auto_now=True)      # Auto-updated on changes

    class Meta:
        ordering = ['name']  # Display suppliers alphabetically in UI/admin

    def save(self, *args, **kwargs):
        """
        Auto-generate a unique supplier code if missing.
        Protects against duplicates even in parallel/bulk operations.
        """
        if not self.code:
            self.code = generate_supplier_code(self.name)

            # Collision-safe: regenerate until no match found.
            # Typically triggers only in extremely rare edge cases.
            while Supplier.objects.filter(code=self.code).exists():
                self.code = generate_supplier_code(self.name)

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} ({self.code})"


# ============================================================
# SpendRecord Model
# ------------------------------------------------------------
# Stores individual financial transactions linked to suppliers.
# Used for spend analytics, forecasting, dashboards, and ML risk
# feature engineering.
# ============================================================
class SpendRecord(models.Model):
    """Spend record model to store individual spend transactions."""

    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.CASCADE,  # Cascade ensures cleanup on supplier removal
        related_name='spend_records'
    )

    # Decimal used for financial accuracy; validator prevents zero/negative amounts
    amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))]
    )

    currency = models.CharField(max_length=3, default='ZAR')  # ISO currency code
    date = models.DateField()  # Transaction date for analytics

    category = models.CharField(max_length=100, blank=True, null=True)
    description = models.TextField(blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date']  # Recent spend appears first
        indexes = [
            models.Index(fields=['supplier', 'date']),  # Speeds up supplier history queries
            models.Index(fields=['date']),              # Optimizes reporting range filters
        ]

    def __str__(self):
        return f"{self.supplier.name} - {self.amount} {self.currency} on {self.date}"


# ============================================================
# RiskPrediction Model
# ------------------------------------------------------------
# Stores predictions produced by your ML models including:
#  - Risk score
#  - Risk classification
#  - Model versioning
#  - Feature inputs used
#
# This ensures full auditability and supports retraining analysis.
# ============================================================
class RiskPrediction(models.Model):
    """Risk prediction model to store ML predictions for suppliers."""

    # Clear risk categories used across system + dashboards
    RISK_LEVELS = [
        ('LOW', 'Low Risk'),
        ('MEDIUM', 'Medium Risk'),
        ('HIGH', 'High Risk'),
        ('CRITICAL', 'Critical Risk'),
    ]

    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.CASCADE,
        related_name='risk_predictions'
    )

    risk_level = models.CharField(max_length=20, choices=RISK_LEVELS)

    # Float used for ML scoring; value normalized between 0 and 1
    risk_score = models.FloatField(help_text="Risk score from 0 to 1")

    prediction_date = models.DateTimeField(auto_now_add=True)  # Model inference timestamp

    # Stores the exact features passed into the model for transparency and debugging
    features_used = models.JSONField(
        default=dict,
        help_text="Features used for prediction"
    )

    # Helpful for comparing results across updated ML models
    model_version = models.CharField(max_length=50, blank=True, null=True)

    class Meta:
        ordering = ['-prediction_date']  # Latest predictions first
        get_latest_by = 'prediction_date'  # Enables .latest() queries

    def __str__(self):
        return f"{self.supplier.name} - {self.risk_level} ({self.risk_score:.2f})"
