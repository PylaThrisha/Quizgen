import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = 'django-insecure-your-secret-key'  # change this for production
DEBUG = True

ALLOWED_HOSTS = []


# Application definition
INSTALLED_APPS = [
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'widget_tweaks',
    # 'jazzmin',  # Temporarily disabled - install with: pip install django-jazzmin
    'django.contrib.admin',
    
    # your app
    'myapp',
]
# In settings.py

JAZZMIN_SETTINGS = {
    # Title on the login screen (19 chars max)
    "site_title": "QuizGen Admin",

    # Title on the brand text
    "site_header": "QuizGen",
    "site_brand": "QuizGen", 

    # Logo for the brand, must be static
    # Make sure this path is correct e.g. 'myapp/static/myapp/logo.png'
    "site_logo": "myapp/images/logo.png",
    "custom_css": "myapp/css/custom_jazzmin.css",
    # Welcome text on the login screen
    "welcome_sign": "Welcome to the QuizGen Admin Panel",

    # Copyright on the footer
    "copyright": "QuizGen Ltd.",

    # The model admin to search from the search bar.
    "search_model": "myapp.CustomUser",

    ############
    # Top Menu #
    ############
    "topmenu_links": [
        {"name": "Home",  "url": "admin:index", "permissions": ["auth.view_user"]},
        {"name": "View Site", "url": "dashboard", "permissions": ["auth.view_user"]},
        {"app": "myapp"},
    ],

    #############
    # Side Menu #
    #############
    "show_sidebar": True,
    "navigation_expanded": True,
    
    # Order of apps in the side menu
    "order_with_respect_to": [
        "myapp.CustomUser", 
        "myapp.Profile", 
        "myapp.Quiz", 
        "myapp.QuizHistory", 
        "myapp.Category", 
        "myapp.SubCategory", 
        "auth"
    ],

    # Custom icons for side menu apps/models
    "icons": {
        "auth": "fas fa-users-cog",
        "auth.Group": "fas fa-users",
        "myapp.CustomUser": "fas fa-user-shield",
        "myapp.Profile": "fas fa-id-card",
        "myapp.Category": "fas fa-tags",
        "myapp.SubCategory": "fas fa-tag",
        "myapp.Quiz": "fas fa-list-alt",
        "myapp.Question": "fas fa-question-circle",
        "myapp.QuizHistory": "fas fa-history",
        "myapp.UserAnswer": "fas fa-check-square",
        "myapp.AIGenerationLog": "fas fa-robot",
    },

    #############
    # UI Tweaks #
    #############
    "show_ui_builder": True, # This adds a live theme customizer
    "theme": "slate",      # This sets a modern dark theme
    
    "changeform_format": "collapsible",
    "changeform_format_overrides": {
        "auth.user": "collapsible",
        "auth.group": "vertical_tabs",
    },
}
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'quizgen.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / "templates"],  # your templates folder
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',  # REQUIRED
                'django.template.context_processors.media',    # ADD THIS FOR MEDIA FILES
                'django.contrib.auth.context_processors.auth',  # REQUIRED
                'django.contrib.messages.context_processors.messages',  # REQUIRED
            ],
        },
    },
]

WSGI_APPLICATION = 'quizgen.wsgi.application'


# Database
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}


# Password validation → allow weak/simple passwords
AUTH_PASSWORD_VALIDATORS = []


# Internationalization
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True


# Static files
STATIC_URL = 'static/'
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / 'staticfiles'

# Media files (user uploads)
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'


# Default primary key field type
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


# Custom user model
AUTH_USER_MODEL = 'myapp.CustomUser'


# Authentication backends → custom + default
AUTHENTICATION_BACKENDS = [
    'myapp.backends.CustomAuthBackend',   
    'django.contrib.auth.backends.ModelBackend',
]


# Gemini API Key
GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY', 'AIzaSyCLF8LtcJ1JYkqnqElpWhaVGl_di78iMP8')

if not GEMINI_API_KEY:
    print("Warning: GEMINI_API_KEY not found in environment variables")


# Login/Logout URLs
LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = 'dashboard'
LOGOUT_REDIRECT_URL = 'landing'


# Email backend (for development)
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'


# Session settings
SESSION_COOKIE_AGE = 1209600  # 2 weeks in seconds
SESSION_SAVE_EVERY_REQUEST = True


# Security settings for production (commented out for development)
"""
# For production, uncomment these:
CSRF_COOKIE_SECURE = True
SESSION_COOKIE_SECURE = True
SECURE_SSL_REDIRECT = True
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'
"""


# Additional settings
USE_L10N = True
USE_THOUSAND_SEPARATOR = True