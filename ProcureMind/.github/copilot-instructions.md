<!-- Copilot / AI agent instructions for ProcureMind -->
# ProcureMind — Agent Instructions

Keep responses concise and actionable. This project is a Django 4 app with ML utilities; follow these repository-specific rules so changes are correct and safe.

1. Project purpose and high-level architecture
- **What**: Procurement analytics web app (dashboard, CSV uploads, supplier risk prediction, spend forecasting).
- **Where**: Django project root is `procuremind/`; main app is `core/`.
- **ML code**: `core/ml_utils.py` trains/predicts and saves models to `models/` as joblib files (e.g. `models/risk_classifier.joblib`).

2. Important files and patterns (refer to these paths)
- `procuremind/settings.py`: DB selection logic — uses MySQL only when `DB_NAME` env var set; otherwise uses SQLite (`db.sqlite3`). Also creates `MODELS_DIR` at startup.
- `core/ml_utils.py`: canonical feature extraction (`get_supplier_features`) and the exact feature order used when training/predicting: [total_spend, avg_spend, max_spend, std_spend, transaction_count, date_range_days, days_since_last, spend_trend, coefficient_of_variation]. Use this ordering when reading/writing model inputs.
- `core/management/commands/load_sample_data.py`: convenient CLI to create test suppliers/spend records: `python manage.py load_sample_data --suppliers 10 --records 50`.
- `core/management/commands/createsuperuser.py`: custom createsuperuser overrides default username to `sthem` (patched at import). Do NOT remove or alter this patch without understanding the module-level monkeypatch behaviour.
- `models/` (project root): persistent storage for trained ML models (joblib). `settings.py` ensures this directory exists.

3. Developer workflows & CLI
- Install: `pip install -r requirements.txt` and create a venv first.
- Migrations: `python manage.py migrate`.
- Run dev server: `python manage.py runserver`.
- Load sample data: `python manage.py load_sample_data --suppliers 10 --records 50`.
- Create superuser: `python manage.py createsuperuser` — default suggestion will be `sthem` (interactive prompt).
- Tests: `python manage.py test`.

4. ML/Model constraints agents must respect
- Training requirements enforced in code:
  - Risk model: requires at least 5 suppliers with spend records (else `ValueError`).
  - Forecast model: requires at least 10 spend records.
- Models and scalers are saved under `models/` with fixed filenames: `risk_classifier.joblib`, `risk_scaler.joblib`, `spend_forecast.joblib`.
- When predicting, `core.ml_utils.predict_supplier_risk` will raise if model/scaler files are missing — prefer calling training routines first or check `MODELS_DIR`.

5. Data & CSV specifics
- Expected CSV columns (from README): `supplier_name`, `amount`, `date` (YYYY-MM-DD) — other columns optional: `currency`, `category`, `description`, `supplier_code`, `country`, `supplier_category`.
- Currency in sample generation is `ZAR`; do not assume USD unless converting explicitly.

6. Coding conventions & safety notes
- Do not change the `createsuperuser` module-level monkeypatch lightly — the command patches `getpass.getuser` and `get_default_username` before Django imports. If you need different behaviour, add a new management command instead of modifying the existing one.
- ML feature ordering and field names are authoritative in `core/ml_utils.py`. Any code that prepares or consumes model inputs/outputs must match the feature vector and filenames exactly.
- `settings.py` controls DB fallback. Tests and local dev commonly run with default SQLite. When adding DB-related code, make it conditional on `settings.DATABASES` configuration.

7. Where to look for examples
- `core/ml_utils.py` — training, predict, and feature logic examples.
- `core/management/commands/*` — how management commands are structured and how sample data is created.
- `README.md` — end-user workflows, CSV examples, and CLI commands.

8. When in doubt
- Prefer non-destructive changes: add new management commands, unit tests, or feature flags rather than altering core behaviours (DB selection, model file names, the createsuperuser monkeypatch).
- If a suggested change affects ML artifact filenames, update `procuremind/settings.py` and `core/ml_utils.py` together and add migration notes in the PR description.

If anything here is unclear or you want more detail about a specific area (models, management commands, or DB setup), tell me which section to expand.
