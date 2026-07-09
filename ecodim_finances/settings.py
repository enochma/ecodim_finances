from pathlib import Path
from django.utils import timezone

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# ============================================
# SÉCURITÉ - À modifier en production
# ============================================
SECRET_KEY = 'django-insecure-%!f2cg&qeo9jg@&o=p^!=o&hc8vn*&^*ia_wnu341t%+$3kv0q'
DEBUG = True
ALLOWED_HOSTS = ['127.0.0.1', 'localhost', '10.145.0.103', 'fzgvgxay1b.localto.net']

# ============================================
# APPLICATIONS INSTALLÉES
# ============================================
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    # Nos applications
    'finances',                    # ← Notre application
    'simple_history',              # ← Pour la traçabilité (non-répudiation)
]

CSRF_TRUSTED_ORIGINS = [
    'https://fzgvgxay1b.localto.net',
]

# ============================================
# MIDDLEWARE
# ============================================
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'simple_history.middleware.HistoryRequestMiddleware',  # ← Pour simple-history
]

ROOT_URLCONF = 'ecodim_finances.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'ecodim_finances.wsgi.application'

# ============================================
# BASE DE DONNÉES
# ============================================
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# ============================================
# VALIDATION DES MOTS DE PASSE
# ============================================
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
        'OPTIONS': {'min_length': 8}
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

# ============================================
# INTERNATIONALISATION
# ============================================
LANGUAGE_CODE = 'fr-fr'
TIME_ZONE = 'Australia/Perth'          # ← Fuseau horaire de l'Australie de l'Ouest
USE_I18N = True
USE_TZ = True

# ============================================
# FICHIERS STATIQUES
# ============================================
STATIC_URL = 'static/'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# ============================================
# CONFIGURATION SIMPLE HISTORY
# ============================================
SIMPLE_HISTORY_HISTORY_ID_USE_UUID = False

# ============================================
# AUTHENTIFICATION - Redirections
# ============================================
LOGIN_REDIRECT_URL = 'finances:dashboard'   # Où aller après connexion
LOGOUT_REDIRECT_URL = 'finances:login'      # Où aller après déconnexion
LOGIN_URL = 'finances:login'                # Page de connexion
# Redirection après connexion
LOGIN_REDIRECT_URL = 'finances:dashboard'

# Redirection après déconnexion
LOGOUT_REDIRECT_URL = 'finances:login'