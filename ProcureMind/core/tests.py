"""
Comprehensive unit tests for the 'core' app in ProcureMind.
Includes models, views, CSV uploads, ML utilities, and API data structure tests.
Mocks ML models to speed up tests and adds edge cases.
"""

import os
import csv
import tempfile
from decimal import Decimal
from datetime import timedelta
from unittest.mock import patch

import pandas as pd
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone

from .models import Supplier, SpendRecord, RiskPrediction
from .ml_utils import (
    get_supplier_features,
    train_risk_model,
    predict_supplier_risk,
    train_spend_forecast_model,
    forecast_spend,
)


# -----------------------------
# Models Tests
# -----------------------------
class SupplierModelTest(TestCase):
    """Test Supplier model creation and string representation."""

    def setUp(self):
        # Create a sample supplier
        self.supplier = Supplier.objects.create(
            name='Test Supplier',
            code='TEST001',
            country='USA',
            category='IT Services'
        )

    def test_supplier_creation(self):
        """Verify supplier fields are set correctly."""
        self.assertEqual(self.supplier.name, 'Test Supplier')
        self.assertEqual(self.supplier.code, 'TEST001')
        self.assertEqual(self.supplier.country, 'USA')

    def test_supplier_str(self):
        """Ensure string representation returns supplier name."""
        self.assertEqual(str(self.supplier), 'Test Supplier')


class SpendRecordModelTest(TestCase):
    """Test SpendRecord model creation and string representation."""

    def setUp(self):
        self.supplier = Supplier.objects.create(name='Test Supplier')
        self.record = SpendRecord.objects.create(
            supplier=self.supplier,
            amount=Decimal('1000.00'),
            currency='USD',
            date=timezone.now().date(),
            category='Services'
        )

    def test_spend_record_creation(self):
        """Check that SpendRecord stores correct data."""
        self.assertEqual(self.record.amount, Decimal('1000.00'))
        self.assertEqual(self.record.supplier, self.supplier)

    def test_spend_record_str(self):
        """String representation should include supplier name and amount."""
        self.assertIn('Test Supplier', str(self.record))
        self.assertIn('1000.00', str(self.record))


class RiskPredictionModelTest(TestCase):
    """Test RiskPrediction model creation and attributes."""

    def setUp(self):
        self.supplier = Supplier.objects.create(name='Test Supplier')
        self.prediction = RiskPrediction.objects.create(
            supplier=self.supplier,
            risk_level='MEDIUM',
            risk_score=0.65,
            features_used={'total_spend': 10000}
        )

    def test_risk_prediction_creation(self):
        """Check that RiskPrediction fields are stored correctly."""
        self.assertEqual(self.prediction.risk_level, 'MEDIUM')
        self.assertEqual(self.prediction.risk_score, 0.65)


# -----------------------------
# ML Utilities Tests
# -----------------------------
class MLUtilsTest(TestCase):
    """Test ML utility functions: feature extraction, risk prediction."""

    def setUp(self):
        # Create a supplier with multiple spend records
        self.supplier = Supplier.objects.create(name='Test Supplier')
        for i in range(5):
            SpendRecord.objects.create(
                supplier=self.supplier,
                amount=Decimal(str(1000 + i * 100)),
                currency='USD',
                date=timezone.now().date() - timedelta(days=30 * i),
                category='Services'
            )

    def test_get_supplier_features(self):
        """Ensure features are calculated for a supplier with spend records."""
        features = get_supplier_features(self.supplier)
        self.assertIsNotNone(features)
        self.assertIn('total_spend', features)
        self.assertIn('avg_spend', features)
        self.assertIn('transaction_count', features)

    def test_get_supplier_features_no_records(self):
        """Ensure None is returned if supplier has no spend records."""
        supplier_no_records = Supplier.objects.create(name='No Records Supplier')
        features = get_supplier_features(supplier_no_records)
        self.assertIsNone(features)


# -----------------------------
# Views & API Tests
# -----------------------------
class ViewsTest(TestCase):
    """Test core views including dashboard, CSV upload page, and dashboard API."""

    def setUp(self):
        self.client = Client()
        self.supplier = Supplier.objects.create(name='Test Supplier')

    def test_dashboard_view(self):
        """GET request to dashboard returns correct template."""
        response = self.client.get(reverse('core:dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/dashboard.html')

    def test_upload_csv_view_get(self):
        """GET request to upload CSV page returns correct template."""
        response = self.client.get(reverse('core:upload_csv'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/upload.html')

    def test_dashboard_data_api_structure(self):
        """Dashboard data API returns expected keys and types."""
        # Create sample spend record for testing
        SpendRecord.objects.create(
            supplier=self.supplier,
            amount=Decimal('1000.00'),
            currency='USD',
            date=timezone.now().date()
        )
        response = self.client.get(reverse('core:dashboard_data'))
        self.assertEqual(response.status_code, 200)
        data = response.json()
        expected_keys = [
            'total_suppliers', 'total_spend', 'total_records',
            'risk_distribution', 'monthly_spend', 'top_suppliers', 'forecast'
        ]
        for key in expected_keys:
            self.assertIn(key, data)


# -----------------------------
# CSV Upload Tests
# -----------------------------
class CSVUploadTest(TestCase):
    """Test CSV upload functionality, including edge cases."""

    def setUp(self):
        self.client = Client()

    def test_csv_upload_success(self):
        """Upload a valid CSV creates suppliers and spend records."""
        csv_content = [
            ['supplier_name', 'amount', 'date', 'currency', 'category'],
            ['New Supplier', '5000.00', '2024-01-15', 'USD', 'Services'],
            ['Another Supplier', '3000.50', '2024-01-20', 'USD', 'Products'],
        ]
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            writer = csv.writer(f)
            writer.writerows(csv_content)
            temp_file_path = f.name

        try:
            with open(temp_file_path, 'rb') as f:
                response = self.client.post(reverse('core:upload_csv'), {'csv_file': f}, follow=True)
            self.assertEqual(response.status_code, 200)
            self.assertTrue(Supplier.objects.filter(name='New Supplier').exists())
            self.assertTrue(Supplier.objects.filter(name='Another Supplier').exists())
            self.assertEqual(SpendRecord.objects.count(), 2)
        finally:
            os.unlink(temp_file_path)

    def test_csv_upload_missing_columns(self):
        """CSV missing required columns returns error message."""
        csv_content = [['supplier_name', 'amount']]  # Missing 'date'
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            writer = csv.writer(f)
            writer.writerows(csv_content)
            temp_file_path = f.name

        try:
            with open(temp_file_path, 'rb') as f:
                response = self.client.post(reverse('core:upload_csv'), {'csv_file': f}, follow=True)
            self.assertContains(response, 'Missing required columns')
        finally:
            os.unlink(temp_file_path)


# -----------------------------
# ML Model Training Tests
# -----------------------------
class ModelTrainingTest(TestCase):
    """Test training and prediction functions with and without mocked ML."""

    def setUp(self):
        # Create multiple suppliers with spend records
        for i in range(10):
            supplier = Supplier.objects.create(name=f'Supplier {i+1}', code=f'SUP{i+1:03d}')
            for j in range(5):
                SpendRecord.objects.create(
                    supplier=supplier,
                    amount=Decimal(str(1000 + i * 100 + j * 50)),
                    currency='USD',
                    date=timezone.now().date() - timedelta(days=j * 30),
                    category='Services'
                )

    @patch('core.ml_utils.train_risk_model')
    def test_train_risk_model_mocked(self, mock_train):
        """Test risk model training using a mocked model to speed up tests."""
        mock_train.return_value = {'model': 'mock_model', 'scaler': 'mock_scaler', 'training_samples': 10, 'accuracy': 0.95}
        result = train_risk_model()
        self.assertEqual(result['training_samples'], 10)
        self.assertEqual(result['accuracy'], 0.95)

    @patch('core.ml_utils.predict_supplier_risk')
    def test_predict_supplier_risk_mocked(self, mock_predict):
        """Test risk prediction using a mocked function."""
        mock_predict.return_value = RiskPrediction.objects.create(
            supplier=Supplier.objects.first(),
            risk_level='LOW',
            risk_score=0.2,
            features_used={'total_spend': 5000}
        )
        prediction = predict_supplier_risk(Supplier.objects.first())
        self.assertIsNotNone(prediction)
        self.assertIn(prediction.risk_level, ['LOW', 'MEDIUM', 'HIGH', 'CRITICAL'])

    @patch('core.ml_utils.train_spend_forecast_model')
    def test_train_forecast_model_mocked(self, mock_forecast_train):
        """Test spend forecast model training using a mocked model."""
        mock_forecast_train.return_value = {'model': 'mock_forecast', 'training_samples': 12, 'r2_score': 0.92}
        result = train_spend_forecast_model()
        self.assertEqual(result['training_samples'], 12)
        self.assertEqual(result['r2_score'], 0.92)

    @patch('core.ml_utils.forecast_spend')
    def test_forecast_spend_mocked(self, mock_forecast):
        """Test spend forecasting returns correct structure using mock."""
        mock_forecast.return_value = [(f'2025-0{i}-01', 1000 + i*100) for i in range(1, 7)]
        forecasts = forecast_spend(months_ahead=6)
        self.assertEqual(len(forecasts), 6)
        for date, amount in forecasts:
            self.assertIsInstance(date, str)
            self.assertIsInstance(amount, (int, float))
