"""
Django settings for the ProcureMind project.

This configuration file contains both development defaults and
environment-based overrides. The goal is to keep the file clear,
well-structured, and production-ready while still supporting a fast,
developer-friendly workflow.

NOTE:
    - DEBUG is enabled by default for local development.
    - Environment variable–based database selection allows switching
      between MySQL and SQLite without modifying code.
"""

from pathlib import Path
import os

# ------------------------------------------------------------
# Base Directory Configuration
# ------------------------------------------------------------
# BASE_DIR represents the root of the Django project. Paths throughout the
# project use this as an anchor to maintain OS-independent consistency.
BASE_DIR = Path(__file__).resolve().parent.parent


# ------------------------------------------------------------
# Security & Debug Configuration
# ------------------------------------------------------------
# WARNING: This key is for development. Replace in production!
SECRET_KEY = 'django-insecure-dev-key-change-in-production'

# DEBUG mode should NEVER be enabled in production environments.
DEBUG = True

# Hosts allowed to serve the project. In production, explicitly whitelist hosts.
ALLOWED_HOSTS = []


# ------------------------------------------------------------
# Installed Applications
# ------------------------------------------------------------
# Includes Django defaults and the custom 'core' application where business
# logic, ML models, and procurement features are implemented.
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    # Application modules
    'core',
]


# ------------------------------------------------------------
# Middleware Stack
# ------------------------------------------------------------
# Handles security, session management, authentication, request processing,
# CSRF protection, and clickjacking prevention.
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]


# ------------------------------------------------------------
# URL & Template Configuration
# ------------------------------------------------------------
ROOT_URLCONF = 'procuremind.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',

        # Global template directory (used for shared templates like layout files)
        'DIRS': [BASE_DIR / 'templates'],

        # Automatically discover templates inside each app
        'APP_DIRS': True,

        'OPTIONS': {
            'context_processors': [
                # Provides debug context (visible when DEBUG=True)
                'django.template.context_processors.debug',

                # Adds request object to templates
                'django.template.context_processors.request',

                # Authentication & messaging support
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'procuremind.wsgi.application'


# ------------------------------------------------------------
# Database Configuration (MySQL with SQLite fallback)
# ------------------------------------------------------------
"""
The project prefers MySQL when environment variables are provided.
This makes it cloud/deployment friendly.

If environment variables are missing, the settings fall back to SQLite,
ensuring the project always runs locally without requiring MySQL setup.
"""

mysql_config = {
    'ENGINE': 'django.db.backends.mysql',
    'NAME': os.environ.get('DB_NAME', 'procuremind'),
    'USER': os.environ.get('DB_USER', 'root'),
    'PASSWORD': os.environ.get('DB_PASSWORD', 'RareZeusGod7'),
    'HOST': os.environ.get('DB_HOST', 'localhost'),
    'PORT': os.environ.get('DB_PORT', '3306'),
}

# Switch to MySQL IF AND ONLY IF DB_NAME env variable is set.
# Otherwise use SQLite for simplicity and portability.
if os.environ.get('DB_NAME'):
    DATABASES = {'default': mysql_config}
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }


# ------------------------------------------------------------
# Authentication & Password Policies
# ------------------------------------------------------------
# These validators help enforce strong user credentials.
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]


# ------------------------------------------------------------
# Localization & Time Configuration
# ------------------------------------------------------------
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True


# ------------------------------------------------------------
# Static & Media File Handling
# ------------------------------------------------------------
# STATICFILES_DIRS: For development static assets
# STATIC_ROOT: Directory used when running `collectstatic` for production.
STATIC_URL = 'static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'

# Media storage (uploaded files)
MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'


# ------------------------------------------------------------
# Django Project Defaults
# ------------------------------------------------------------
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


# ------------------------------------------------------------
# Machine Learning Models Directory
# ------------------------------------------------------------
"""
Directory where trained ML models are stored.

This ensures:
    - Models persist across server restarts
    - Training logic always saves to a known location
    - Deployment environments remain consistent
"""
MODELS_DIR = BASE_DIR / 'models'
MODELS_DIR.mkdir(exist_ok=True)  # Automatically create the folder if missing
