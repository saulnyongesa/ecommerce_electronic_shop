from .base import *  # noqa: F401,F403
from .base import INSTALLED_APPS, env

DEBUG = False

ALLOWED_HOSTS = env.list('ALLOWED_HOSTS', default=[])

DATABASES = {
    'default': env.db('DATABASE_URL'),
}

SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

INSTALLED_APPS = INSTALLED_APPS + ['cloudinary_storage', 'cloudinary']

CLOUDINARY_STORAGE = {
    'CLOUDINARY_URL': env('CLOUDINARY_URL', default=''),
}

STORAGES = {
    'default': {
        'BACKEND': 'cloudinary_storage.storage.MediaCloudinaryStorage',
    },
    'staticfiles': {
        'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage',
    },
}
