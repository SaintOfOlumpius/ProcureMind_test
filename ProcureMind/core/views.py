"""
Core Views Module
-----------------
This file contains all view logic for the core app, including:
- Dashboard data aggregation
- CSV upload and validation
- ML model training (risk + forecasting)
- Risk prediction execution
- Spend forecasting

The goal of this module is to keep the logic clean, readable, and
consistent with Django best practices.
"""

import pandas as pd
from decimal import Decimal, InvalidOperation
from datetime import datetime

from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.contrib import messages
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from .models import Supplier, SpendRecord, RiskPrediction
from .ml_utils import (
    train_risk_model,
    predict_supplier_risk,
    train_spend_forecast_model,
    forecast_spend,
    get_supplier_features,
)


# ============================================================
#                        DASHBOARD VIEWS
# ============================================================

def dashboard(request):
    """
    Render the main supply chain analytics dashboard.

    This view loads the UI only — the actual analytics data is
    fetched via AJAX from `dashboard_data()`.
    """
    return render(request, 'core/dashboard.html')


def dashboard_data(request):
    """
    API endpoint returning JSON data for dashboard charts.
    This includes:
    - Supplier stats
    - Spend summaries
    - Risk distribution
    - Monthly trend analysis
    - Spend forecasting results (if available)
    """
    try:
        # --------------------
        # Supplier statistics
        # --------------------
        total_suppliers = Supplier.objects.count()
        total_records = SpendRecord.objects.count()

        # Sum all spend amounts safely by converting to float
        total_spend = sum(float(record.amount) for record in SpendRecord.objects.all())

        # --------------------
        # Risk distribution
        # --------------------
        risk_distribution = {
            level: RiskPrediction.objects.filter(risk_level=level).count()
            for level in ['LOW', 'MEDIUM', 'HIGH', 'CRITICAL']
        }

        # -----------------------------------------
        # Monthly spend (last 6 months)
        # -----------------------------------------
        six_months_ago = timezone.now().date() - timezone.timedelta(days=180)
        recent_records = SpendRecord.objects.filter(date__gte=six_months_ago)

        monthly_spend = {}
        for record in recent_records:
            month_key = record.date.strftime("%Y-%m")
            monthly_spend.setdefault(month_key, 0)
            monthly_spend[month_key] += float(record.amount)

        # Sort by month so charts appear sequential
        sorted_months = sorted(monthly_spend.keys())
        monthly_spend_data = {
            "labels": sorted_months,
            "values": [monthly_spend[m] for m in sorted_months]
        }

        # -----------------------------------------
        # Top suppliers by spend
        # -----------------------------------------
        supplier_spend = {}
        for record in SpendRecord.objects.all():
            supplier_id = record.supplier.id

            # Initialize supplier if new
            if supplier_id not in supplier_spend:
                supplier_spend[supplier_id] = {
                    "name": record.supplier.name,
                    "total": 0
                }

            supplier_spend[supplier_id]["total"] += float(record.amount)

        # Top 10 suppliers
        top_suppliers = sorted(
            supplier_spend.values(),
            key=lambda x: x["total"],
            reverse=True
        )[:10]

        # -----------------------------------------
        # Spend Forecast (if model trained)
        # -----------------------------------------
        try:
            forecasts = forecast_spend(months_ahead=6)
            forecast_data = {
                "labels": [f[0] for f in forecasts],
                "values": [float(f[1]) for f in forecasts],
            }
        except Exception:
            forecast_data = None  # Forecasting model not trained

        # Final JSON response
        return JsonResponse({
            "total_suppliers": total_suppliers,
            "total_spend": total_spend,
            "total_records": total_records,
            "risk_distribution": risk_distribution,
            "monthly_spend": monthly_spend_data,
            "top_suppliers": top_suppliers,
            "forecast": forecast_data,
        })

    except Exception as e:
        # Return error with HTTP 500
        return JsonResponse({"error": str(e)}, status=500)


# ============================================================
#                        CSV UPLOAD
# ============================================================

@require_http_methods(["GET", "POST"])
def upload_csv(request):
    """
    Handle upload and processing of spend CSV files.

    Expected CSV fields:
    - supplier_name (required)
    - amount (required)
    - date (required)
    - currency (optional)
    - category (optional)
    - description (optional)
    """
    if request.method == "GET":
        return render(request, "core/upload.html")

    # Ensure file was uploaded
    if "csv_file" not in request.FILES:
        messages.error(request, "No file uploaded.")
        return redirect("core:upload_csv")

    csv_file = request.FILES["csv_file"]

    try:
        df = pd.read_csv(csv_file)

        # Validate required columns
        required_cols = ["supplier_name", "amount", "date"]
        missing_cols = [col for col in required_cols if col not in df.columns]

        if missing_cols:
            messages.error(request, f"Missing required columns: {', '.join(missing_cols)}")
            return redirect("core:upload_csv")

        created_count = 0
        error_count = 0
        errors = []

        # -----------------------------------------
        # Process CSV rows
        # -----------------------------------------
        for index, row in df.iterrows():
            try:
                # Create or fetch supplier
                supplier, _ = Supplier.objects.get_or_create(
                    name=row["supplier_name"].strip(),
                    defaults={
                        "code": row.get("supplier_code", ""),
                        "country": row.get("country", ""),
                        "category": row.get("supplier_category", ""),
                    },
                )

                # Validate numerical amount
                try:
                    amount = Decimal(str(row["amount"]))
                except (InvalidOperation, ValueError):
                    errors.append(f"Row {index + 2}: Invalid amount '{row['amount']}'")
                    error_count += 1
                    continue

                # Validate date formats
                try:
                    if isinstance(row["date"], str):
                        date = datetime.strptime(row["date"], "%Y-%m-%d").date()
                    else:
                        date = pd.to_datetime(row["date"]).date()
                except (ValueError, TypeError):
                    errors.append(f"Row {index + 2}: Invalid date '{row['date']}'")
                    error_count += 1
                    continue

                # Create spend record
                SpendRecord.objects.create(
                    supplier=supplier,
                    amount=amount,
                    currency=row.get("currency", "ZAR"),
                    date=date,
                    category=row.get("category", ""),
                    description=row.get("description", ""),
                )
                created_count += 1

            except Exception as e:
                error_count += 1
                errors.append(f"Row {index + 2}: {str(e)}")

        # Success + error messages
        if created_count:
            messages.success(request, f"Successfully imported {created_count} spend records.")

        if error_count:
            messages.warning(request, f"{error_count} records failed to import.")
            messages.error(request, "Errors: " + "; ".join(errors[:10]))

        return redirect("core:dashboard")

    except Exception as e:
        messages.error(request, f"Error processing CSV: {str(e)}")
        return redirect("core:upload_csv")


# ============================================================
#                   RISK MODEL TRAINING
# ============================================================

@require_http_methods(["POST"])
def train_model(request):
    """
    Train the supplier risk classification model.
    Uses ML helpers found in ml_utils.py.
    """
    try:
        result = train_risk_model()

        messages.success(
            request,
            (
                f"Model trained successfully! "
                f"Training samples: {result['training_samples']}, "
                f"Test samples: {result['test_samples']}, "
                f"Accuracy: {result['accuracy']:.2%}"
                if result.get("accuracy") is not None
                else "Model trained!"
            ),
        )

    except ValueError as e:
        messages.error(request, f"Training failed: {str(e)}")

    except Exception as e:
        messages.error(request, f"Unexpected error: {str(e)}")

    return redirect("core:dashboard")


# ============================================================
#                   RISK PREDICTION EXECUTION
# ============================================================

@require_http_methods(["POST"])
def predict_risk(request):
    """
    Predict supplier risk for all suppliers with spend data.
    Saves RiskPrediction rows for each prediction.
    """
    try:
        suppliers = Supplier.objects.all()

        if not suppliers.exists():
            messages.error(request, "No suppliers found.")
            return redirect("core:dashboard")

        predicted_count = 0
        error_count = 0

        # Loop through each supplier
        for supplier in suppliers:
            try:
                # Only predict if supplier has spend history
                if not SpendRecord.objects.filter(supplier=supplier).exists():
                    continue

                predict_supplier_risk(supplier)
                predicted_count += 1

            except Exception:
                error_count += 1
                continue

        # Feedback
        if predicted_count:
            messages.success(request, f"Generated risk predictions for {predicted_count} suppliers.")

        if error_count:
            messages.warning(request, f"Failed predictions for {error_count} suppliers.")

        if predicted_count == 0:
            messages.error(
                request,
                "No predictions generated — ensure suppliers have spend records and the model is trained."
            )

    except Exception as e:
        messages.error(request, f"Prediction failed: {str(e)}")

    return redirect("core:dashboard")


# ============================================================
#                 SPEND FORECAST MODEL TRAINING
# ============================================================

@require_http_methods(["POST"])
def train_forecast_model(request):
    """
    Train the spend forecasting regression model.
    """
    try:
        result = train_spend_forecast_model()

        messages.success(
            request,
            (
                f"Forecast model trained! "
                f"Training samples: {result['training_samples']}, "
                f"R² Score: {result['r2_score']:.2%}"
            ),
        )

    except ValueError as e:
        messages.error(request, f"Training failed: {str(e)}")

    except Exception as e:
        messages.error(request, f"Unexpected error: {str(e)}")

    return redirect("core:dashboard")
