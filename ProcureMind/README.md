# ProcureMind

A Django 4 web application for procurement analytics, supplier risk prediction, and spend forecasting.

## Features

- **Supplier Management**: Track suppliers with detailed information
- **Spend Records**: Upload and manage spend data via CSV
- **Risk Prediction**: ML-powered supplier risk assessment using RandomForest classifier
- **Spend Forecasting**: Linear regression model for future spend predictions
- **Dashboard**: Interactive charts and analytics using Chart.js
- **Admin Interface**: Full Django admin integration

## Requirements

- Python 3.8+
- Django 4.2+
- MySQL (optional, falls back to SQLite)

## Installation

1. **Clone or navigate to the project directory**

2. **Create a virtual environment** (recommended):
```bash

source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**:
```bash
pip install -r requirements.txt
```

4. **Configure database** (optional):
   - For MySQL, set environment variables:
     ```bash
     export DB_NAME= ProcureMind
     export DB_USER=root
     export DB_PASSWORD=your_password
     export DB_HOST=localhost
     export DB_PORT=3306
     ```
   - If not set, the app will automatically use SQLite

> Note: this repository has a nested project folder. The Django `manage.py` script lives at
> `ProcureMind/manage.py` (i.e. the inner `ProcureMind` directory). Run the commands below either
> from that inner folder or by referencing the `manage.py` path explicitly (examples shown).

5. **Run migrations**:
```bash
# Option A - change into the inner project folder (recommended for interactive commands):
cd ProcureMind
python manage.py migrate

# Option B - run without changing directory by using the explicit path to manage.py:
# python ProcureMind/manage.py migrate
```

6. **Create a superuser** (for admin access):
```bash
python manage.py createsuperuser
```
   - When prompted for username, the default suggestion will be "sthem" (you can change it or press Enter to use it)
   - Enter your email address
   - Enter a secure password

7. **Load sample data** (optional):
```bash
python manage.py load_sample_data --suppliers 10 --records 50
```

8. **Run the development server**:
```bash
python manage.py runserver
```

9. **Access the application**:
   - Dashboard: http://127.0.0.1:8000/
   - Admin: http://127.0.0.1:8000/admin/

## Usage

### Uploading Spend Data

1. Navigate to the "Upload CSV" page
2. Prepare a CSV file with the following columns:
   - **Required**: `supplier_name`, `amount`, `date` (YYYY-MM-DD format)
   - **Optional**: `currency`, `category`, `description`, `supplier_code`, `country`, `supplier_category`
3. Upload the CSV file
4. The system will automatically create suppliers and spend records

### Training Models

1. **Train Risk Model**: Click "Train Risk Model" on the dashboard
   - Requires at least 5 suppliers with spend records
   - Trains a RandomForest classifier for supplier risk prediction
   - Model is saved to `models/risk_classifier.joblib`

2. **Predict Risk**: Click "Predict Risk" on the dashboard
   - Generates risk predictions for all suppliers with spend records
   - Results are saved to the database

3. **Spend Forecast**: The forecast model is automatically trained when you have sufficient data
   - Requires at least 10 spend records
   - Model is saved to `models/spend_forecast.joblib`

### Example CSV Format

```csv
supplier_name,amount,date,currency,category,description
Acme Corporation,15000.50,2024-01-15,USD,IT Services,Monthly service fee
Tech Solutions Inc,8500.00,2024-01-20,USD,Software,License renewal
Global Supplies Ltd,3200.75,2024-02-01,USD,Office Supplies,Office equipment
```

## Project Structure

```
procuremind/
├── core/                    # Main application
│   ├── management/
│   │   └── commands/        # Management commands
│   ├── migrations/          # Database migrations
│   ├── models.py           # Data models
│   ├── views.py            # View functions
│   ├── urls.py             # URL routing
│   ├── admin.py            # Admin configuration
│   └── ml_utils.py         # ML utilities
├── models/                  # Saved ML models (joblib files)
├── templates/              # HTML templates
├── static/                 # Static files
├── media/                  # Uploaded files
├── procuremind/            # Project settings
│   ├── settings.py         # Django settings
│   ├── urls.py             # Root URL config
│   └── wsgi.py             # WSGI config
├── manage.py               # Django management script
├── requirements.txt        # Python dependencies
└── README.md              # This file
```

## Models

### Supplier
- Stores supplier information (name, code, country, category)

### SpendRecord
- Individual spend transactions linked to suppliers
- Includes amount, currency, date, category, description

### RiskPrediction
- ML-generated risk predictions for suppliers
- Stores risk level (LOW, MEDIUM, HIGH, CRITICAL), risk score, and features used

## Machine Learning

### Risk Prediction Model
- **Algorithm**: RandomForest Classifier
- **Features**: 
  - Total spend, average spend, max spend, std spend
  - Transaction count, date range, days since last transaction
  - Spend trend, coefficient of variation
- **Output**: Risk level and confidence score

### Spend Forecast Model
- **Algorithm**: Linear Regression
- **Input**: Historical monthly spend data
- **Output**: Forecasted spend for next N months

## Testing

Run the test suite:
```bash
python manage.py test
```

## API Endpoints

- `GET /` - Dashboard
- `GET /upload/` - CSV upload page
- `POST /upload/` - Upload CSV file
- `POST /train/` - Train risk model
- `POST /predict/` - Predict risk for all suppliers
- `GET /api/dashboard-data/` - JSON data for dashboard charts

## Error Handling

The application includes comprehensive error handling:
- CSV upload validation
- Model training validation
- Database connection fallback
- User-friendly error messages

## Database

- **Default**: SQLite (db.sqlite3)
- **Optional**: MySQL (configure via environment variables)
- Automatic fallback to SQLite if MySQL is not configured

## Static Files

Collect static files for production:
```bash
python manage.py collectstatic
```



## License

This project is provided as-is for demonstration purposes.


Disclamer: due to my lack of experince with django and the time frame i did use the assistance of AI but the code logic and structure is mine hence i hope that still speaks for my skills




