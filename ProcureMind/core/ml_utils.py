"""
Machine Learning utilities for supplier risk prediction and spend forecasting.
"""
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
import joblib
from pathlib import Path
from django.conf import settings
from django.utils import timezone
from datetime import datetime, timedelta
from .models import Supplier, SpendRecord, RiskPrediction


def get_supplier_features(supplier):
    """
    Extract aggregated features from supplier's spend records.
    Returns a dictionary of features for ML model.
    """
    spend_records = SpendRecord.objects.filter(supplier=supplier)
    
    if not spend_records.exists():
        return None
    
    amounts = [float(record.amount) for record in spend_records]
    dates = [record.date for record in spend_records]
    
    # Calculate features
    total_spend = sum(amounts)
    avg_spend = np.mean(amounts) if amounts else 0
    max_spend = max(amounts) if amounts else 0
    min_spend = min(amounts) if amounts else 0
    std_spend = np.std(amounts) if len(amounts) > 1 else 0
    
    # Transaction count
    transaction_count = len(amounts)
    
    # Time-based features
    if dates:
        date_range = (max(dates) - min(dates)).days
        days_since_last = (timezone.now().date() - max(dates)).days
        days_since_first = (timezone.now().date() - min(dates)).days
    else:
        date_range = 0
        days_since_last = 0
        days_since_first = 0
    
    # Spend trend (simple linear trend)
    if len(amounts) > 1 and date_range > 0:
        spend_trend = np.polyfit(range(len(amounts)), amounts, 1)[0] if len(amounts) > 1 else 0
    else:
        spend_trend = 0
    
    # Variability (coefficient of variation)
    cv = (std_spend / avg_spend) if avg_spend > 0 else 0
    
    features = {
        'total_spend': total_spend,
        'avg_spend': avg_spend,
        'max_spend': max_spend,
        'min_spend': min_spend,
        'std_spend': std_spend,
        'transaction_count': transaction_count,
        'date_range_days': date_range,
        'days_since_last': days_since_last,
        'days_since_first': days_since_first,
        'spend_trend': spend_trend,
        'coefficient_of_variation': cv,
    }
    
    return features


def prepare_training_data():
    """
    Prepare training data from existing suppliers and their risk predictions.
    Returns X (features) and y (labels) for training.
    """
    suppliers = Supplier.objects.all()
    X = []
    y = []
    
    for supplier in suppliers:
        features = get_supplier_features(supplier)
        if features is None:
            continue
        
        # Get latest risk prediction if exists
        latest_prediction = RiskPrediction.objects.filter(supplier=supplier).first()
        
        if latest_prediction:
            # Use existing prediction as label
            risk_map = {'LOW': 0, 'MEDIUM': 1, 'HIGH': 2, 'CRITICAL': 3}
            label = risk_map.get(latest_prediction.risk_level, 1)
        else:
            # Generate synthetic label based on features (for initial training)
            # Higher risk for: high variability, declining trend, long gaps
            risk_score = 0
            if features['coefficient_of_variation'] > 0.5:
                risk_score += 1
            if features['spend_trend'] < -1000:  # Declining spend
                risk_score += 1
            if features['days_since_last'] > 90:  # Long gap
                risk_score += 1
            if features['transaction_count'] < 3:  # Few transactions
                risk_score += 1
            
            label = min(risk_score, 3)  # Cap at 3 (CRITICAL)
        
        X.append([
            features['total_spend'],
            features['avg_spend'],
            features['max_spend'],
            features['std_spend'],
            features['transaction_count'],
            features['date_range_days'],
            features['days_since_last'],
            features['spend_trend'],
            features['coefficient_of_variation'],
        ])
        y.append(label)
    
    return np.array(X), np.array(y)


def train_risk_model():
    """
    Train a RandomForest classifier for supplier risk prediction.
    Returns the trained model and saves it to disk.
    """
    X, y = prepare_training_data()
    
    if len(X) < 5:  # Need minimum samples
        raise ValueError("Insufficient data for training. Need at least 5 suppliers with spend records.")
    
    # Split data
    if len(X) > 10:
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    else:
        X_train, y_train = X, y
        X_test, y_test = None, None
    
    # Scale features
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    
    # Train model
    model = RandomForestClassifier(n_estimators=100, random_state=42, max_depth=10)
    model.fit(X_train_scaled, y_train)
    
    # Save model and scaler
    model_path = settings.MODELS_DIR / 'risk_classifier.joblib'
    scaler_path = settings.MODELS_DIR / 'risk_scaler.joblib'
    
    joblib.dump(model, model_path)
    joblib.dump(scaler, scaler_path)
    
    # Calculate accuracy if test set exists
    accuracy = None
    if X_test is not None:
        X_test_scaled = scaler.transform(X_test)
        accuracy = model.score(X_test_scaled, y_test)
    
    return {
        'model': model,
        'scaler': scaler,
        'accuracy': accuracy,
        'training_samples': len(X_train),
        'test_samples': len(X_test) if X_test is not None else 0,
    }


def predict_supplier_risk(supplier):
    """
    Predict risk for a single supplier using the trained model.
    Returns risk level and score.
    """
    model_path = settings.MODELS_DIR / 'risk_classifier.joblib'
    scaler_path = settings.MODELS_DIR / 'risk_scaler.joblib'
    
    if not model_path.exists() or not scaler_path.exists():
        raise ValueError("Model not trained. Please train the model first.")
    
    # Load model and scaler
    model = joblib.load(model_path)
    scaler = joblib.load(scaler_path)
    
    # Get features
    features = get_supplier_features(supplier)
    if features is None:
        raise ValueError(f"No spend records found for supplier {supplier.name}")
    
    # Prepare feature vector
    X = np.array([[
        features['total_spend'],
        features['avg_spend'],
        features['max_spend'],
        features['std_spend'],
        features['transaction_count'],
        features['date_range_days'],
        features['days_since_last'],
        features['spend_trend'],
        features['coefficient_of_variation'],
    ]])
    
    # Scale and predict
    X_scaled = scaler.transform(X)
    prediction = model.predict(X_scaled)[0]
    probabilities = model.predict_proba(X_scaled)[0]
    
    # Map prediction to risk level
    risk_map = {0: 'LOW', 1: 'MEDIUM', 2: 'HIGH', 3: 'CRITICAL'}
    risk_level = risk_map.get(prediction, 'MEDIUM')
    risk_score = float(probabilities[prediction])
    
    # Save prediction
    risk_prediction = RiskPrediction.objects.create(
        supplier=supplier,
        risk_level=risk_level,
        risk_score=risk_score,
        features_used=features,
        model_version='v1.0'
    )
    
    return risk_prediction


def train_spend_forecast_model():
    """
    Train a linear regression model for spend forecasting.
    Returns the trained model and saves it to disk.
    """
    # Get all spend records
    spend_records = SpendRecord.objects.all().order_by('date')
    
    if len(spend_records) < 10:
        raise ValueError("Insufficient data for forecasting. Need at least 10 spend records.")
    
    # Aggregate by month
    df = pd.DataFrame(list(spend_records.values('date', 'amount')))
    df['date'] = pd.to_datetime(df['date'])
    df['month'] = df['date'].dt.to_period('M')
    monthly_spend = df.groupby('month')['amount'].sum().reset_index()
    monthly_spend['month_num'] = range(len(monthly_spend))
    
    X = monthly_spend[['month_num']].values
    y = monthly_spend['amount'].values
    
    # Train model
    model = LinearRegression()
    model.fit(X, y)
    
    # Save model
    model_path = settings.MODELS_DIR / 'spend_forecast.joblib'
    joblib.dump(model, model_path)
    
    # Calculate R² score
    r2_score = model.score(X, y)
    
    return {
        'model': model,
        'r2_score': r2_score,
        'training_samples': len(X),
    }


def forecast_spend(months_ahead=6):
    """
    Forecast future spend using linear regression.
    Returns forecasted values for next N months.
    """
    model_path = settings.MODELS_DIR / 'spend_forecast.joblib'
    
    if not model_path.exists():
        raise ValueError("Forecast model not trained. Please train the model first.")
    
    # Load model
    model = joblib.load(model_path)
    
    # Get last month number from data
    spend_records = SpendRecord.objects.all().order_by('date')
    if not spend_records.exists():
        raise ValueError("No spend records found.")
    
    df = pd.DataFrame(list(spend_records.values('date', 'amount')))
    df['date'] = pd.to_datetime(df['date'])
    df['month'] = df['date'].dt.to_period('M')
    monthly_spend = df.groupby('month')['amount'].sum().reset_index()
    last_month_num = len(monthly_spend) - 1
    
    # Predict future months
    future_months = np.array([[last_month_num + i + 1] for i in range(months_ahead)])
    forecasts = model.predict(future_months)
    
    # Generate dates
    last_date = monthly_spend['month'].iloc[-1].to_timestamp()
    forecast_dates = []
    for i in range(months_ahead):
        next_month = last_date + pd.DateOffset(months=i+1)
        forecast_dates.append(next_month.strftime('%Y-%m'))
    
    return list(zip(forecast_dates, forecasts.tolist()))

