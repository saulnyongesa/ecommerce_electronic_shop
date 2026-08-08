# Project Scaffolding & Environment Setup Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bootstrap the Electronic Shop Django project — directory structure, split settings, requirements files, venv scripts, empty domain apps, and a GitHub Actions → Heroku CI/CD pipeline — with no business logic yet.

**Architecture:** A `config/` Django project package holds settings/urls/wsgi/asgi. Domain logic lives in empty `apps/{core,accounts,products,orders,dashboard}` packages; an `api/` package will host DRF serializers/viewsets per app so templates and API share models without app code depending on DRF. Settings split into `base/dev/prod` selected by `DJANGO_SETTINGS_MODULE`, reading secrets via `django-environ`.

**Tech Stack:** Django 5.x, Python 3.12, Django REST Framework, PostgreSQL (`psycopg2-binary`), `django-environ`, Whitenoise, `django-cloudinary-storage`, pytest-django, ruff, GitHub Actions, Heroku (gunicorn, Procfile).

## Global Constraints

- Django 5.x, Python 3.12 (exact versions pinned in requirements files and `.python_version`).
- Dependency management via pip + `requirements/{base,dev,prod}.txt` — no Poetry/Pipenv.
- Settings are a split package: `config/settings/{base,dev,prod}.py`, chosen via `DJANGO_SETTINGS_MODULE` (defaults to `config.settings.dev`).
- Apps created now: `core`, `accounts`, `products`, `orders`, `dashboard` — empty scaffolds only, no models/views/business logic.
- Static files via Whitenoise; media files via `django-cloudinary-storage` in `prod.py` only (dev uses local `MEDIA_ROOT`).
- CI/CD: GitHub Actions, `test` job (Postgres service, ruff, `migrate --check`, pytest) on every push/PR; `deploy` job (needs `test`, only on push to `main`) ships to Heroku via secrets `HEROKU_API_KEY`, `HEROKU_APP_NAME`, `HEROKU_EMAIL`.
- Primary venv script is PowerShell (`scripts/setup_venv.ps1`) since the dev machine is Windows; a bash twin (`scripts/setup_venv.sh`) ships for portability.
- Reference spec: `docs/superpowers/specs/2026-08-08-project-scaffolding-design.md`.

---

## File Structure

```
ecommerce_electronic_shop/
├── .github/workflows/ci-cd.yml       # Task 8
├── config/
│   ├── __init__.py                    # Task 3
│   ├── settings/
│   │   ├── __init__.py                # Task 4
│   │   ├── base.py                    # Task 4
│   │   ├── dev.py                     # Task 4
│   │   └── prod.py                    # Task 4
│   ├── urls.py                        # Task 3
│   ├── wsgi.py                        # Task 3
│   └── asgi.py                        # Task 3
├── apps/
│   ├── __init__.py                    # Task 5
│   ├── core/{__init__.py,apps.py,models.py,admin.py,tests/{__init__.py,test_smoke.py}}  # Task 5, 7
│   ├── accounts/{__init__.py,apps.py,models.py,admin.py,tests/__init__.py}               # Task 5
│   ├── products/{__init__.py,apps.py,models.py,admin.py,tests/__init__.py}               # Task 5
│   ├── orders/{__init__.py,apps.py,models.py,admin.py,tests/__init__.py}                 # Task 5
│   └── dashboard/{__init__.py,apps.py,models.py,admin.py,tests/__init__.py}              # Task 5
├── api/{__init__.py,urls.py}          # Task 6
├── templates/base.html                # Task 6
├── static/{css/.gitkeep,js/.gitkeep,images/.gitkeep}  # Task 6
├── requirements/{base.txt,dev.txt,prod.txt}  # Task 1
├── scripts/{setup_venv.ps1,setup_venv.sh}    # Task 2
├── manage.py                          # Task 3
├── pytest.ini                         # Task 7
├── Procfile                           # Task 9
├── .python_version                    # Task 9
├── .gitignore                         # Task 9
├── .env.example                       # Task 9
└── README.md                          # Task 9
```

---

### Task 1: Requirements files

**Files:**
- Create: `requirements/base.txt`
- Create: `requirements/dev.txt`
- Create: `requirements/prod.txt`

**Interfaces:**
- Produces: pinned dependency lists later tasks and CI install from (`pip install -r requirements/dev.txt` / `prod.txt`).

- [ ] **Step 1: Create `requirements/base.txt`**

```
Django>=5.0,<5.1
djangorestframework>=3.15,<3.16
psycopg2-binary>=2.9,<3.0
django-environ>=0.11,<0.12
whitenoise>=6.6,<7.0
django-cloudinary-storage>=0.3,<0.4
cloudinary>=1.40,<2.0
gunicorn>=22.0,<23.0
```

- [ ] **Step 2: Create `requirements/dev.txt`**

```
-r base.txt
pytest>=8.0,<9.0
pytest-django>=4.8,<5.0
ruff>=0.5,<0.6
django-debug-toolbar>=4.4,<5.0
```

- [ ] **Step 3: Create `requirements/prod.txt`**

```
-r base.txt
```

- [ ] **Step 4: Verify the files are valid requirement lists**

Run: `pip install --dry-run -r requirements/dev.txt` (from a shell with `pip` on PATH; no venv required yet)
Expected: pip resolves without syntax errors (network/resolution failures on a machine with no internet are fine — this step only checks the file syntax parses; a `-r base.txt` line error would show immediately).

- [ ] **Step 5: Commit**

```bash
git add requirements/base.txt requirements/dev.txt requirements/prod.txt
git commit -m "Add split requirements files (base/dev/prod)"
```

---

### Task 2: Virtual environment setup scripts

**Files:**
- Create: `scripts/setup_venv.ps1`
- Create: `scripts/setup_venv.sh`

**Interfaces:**
- Consumes: `requirements/dev.txt` (Task 1), `.env.example` (Task 9 — not yet created; script must not fail if it's missing yet, only skip the copy).

- [ ] **Step 1: Create `scripts/setup_venv.ps1`**

```powershell
$ErrorActionPreference = "Stop"

if (-not (Test-Path ".venv")) {
    python -m venv .venv
}

& ".venv\Scripts\Activate.ps1"

python -m pip install --upgrade pip
pip install -r requirements/dev.txt

if ((Test-Path ".env.example") -and -not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Created .env from .env.example - update it with real values."
}

Write-Host "Virtual environment ready. Activate with: .venv\Scripts\Activate.ps1"
```

- [ ] **Step 2: Create `scripts/setup_venv.sh`**

```bash
#!/usr/bin/env bash
set -euo pipefail

if [ ! -d ".venv" ]; then
    python3 -m venv .venv
fi

source .venv/bin/activate

pip install --upgrade pip
pip install -r requirements/dev.txt

if [ -f ".env.example" ] && [ ! -f ".env" ]; then
    cp .env.example .env
    echo "Created .env from .env.example - update it with real values."
fi

echo "Virtual environment ready. Activate with: source .venv/bin/activate"
```

- [ ] **Step 3: Make the shell script executable and verify PowerShell script parses**

Run: `chmod +x scripts/setup_venv.sh`
Run: `pwsh -NoProfile -Command "[System.Management.Automation.PSParser]::Tokenize((Get-Content scripts/setup_venv.ps1 -Raw), [ref]$null) | Out-Null; Write-Host 'OK'"` (or, without `pwsh` installed, visually confirm no unmatched braces/quotes)
Expected: `OK`, no parse errors.

- [ ] **Step 4: Commit**

```bash
git add scripts/setup_venv.ps1 scripts/setup_venv.sh
git commit -m "Add venv setup scripts (PowerShell + bash)"
```

---

### Task 3: Django project skeleton (config package, manage.py)

**Files:**
- Create: `manage.py`
- Create: `config/__init__.py`
- Create: `config/urls.py`
- Create: `config/wsgi.py`
- Create: `config/asgi.py`

**Interfaces:**
- Consumes: nothing yet (settings module referenced here is created in Task 4; `config.settings.dev` must exist before `manage.py` will run cleanly, so verification of this task happens after Task 4).
- Produces: `config.urls.urlpatterns` (a list Task 6 appends to via `api.urls` include), `config.wsgi.application`, `config.asgi.application`.

- [ ] **Step 1: Create `manage.py`**

```python
#!/usr/bin/env python
import os
import sys


def main():
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
```

- [ ] **Step 2: Create `config/__init__.py`** (empty file)

- [ ] **Step 3: Create `config/urls.py`**

```python
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('api.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
```

- [ ] **Step 4: Create `config/wsgi.py`**

```python
import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')

application = get_wsgi_application()
```

- [ ] **Step 5: Create `config/asgi.py`**

```python
import os

from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')

application = get_asgi_application()
```

- [ ] **Step 6: Commit** (verification deferred to Task 4 Step 5, since `manage.py check` needs settings to exist)

```bash
git add manage.py config/__init__.py config/urls.py config/wsgi.py config/asgi.py
git commit -m "Add Django project skeleton (config package, manage.py)"
```

---

### Task 4: Split settings package

**Files:**
- Create: `config/settings/__init__.py`
- Create: `config/settings/base.py`
- Create: `config/settings/dev.py`
- Create: `config/settings/prod.py`

**Interfaces:**
- Consumes: `config.urls`/`config.wsgi`/`config.asgi` module paths (Task 3, referenced by string in `ROOT_URLCONF`/`WSGI_APPLICATION`/`ASGI_APPLICATION`); `apps.core`/`apps.accounts`/`apps.products`/`apps.orders`/`apps.dashboard` app labels (Task 5 — must exist before `manage.py check` passes).
- Produces: `env` and `BASE_DIR` names importable from `config.settings.base` (used by `dev.py`/`prod.py`).

- [ ] **Step 1: Create `config/settings/__init__.py`** (empty file)

- [ ] **Step 2: Create `config/settings/base.py`**

```python
from pathlib import Path

import environ

BASE_DIR = Path(__file__).resolve().parent.parent.parent

env = environ.Env()
environ.Env.read_env(BASE_DIR / '.env')

SECRET_KEY = env('SECRET_KEY', default='django-insecure-scaffold-key-change-me')

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'apps.core',
    'apps.accounts',
    'apps.products',
    'apps.orders',
    'apps.dashboard',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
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

WSGI_APPLICATION = 'config.wsgi.application'
ASGI_APPLICATION = 'config.asgi.application'

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

STATIC_URL = 'static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'

MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.SessionAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticatedOrReadOnly',
    ],
}
```

- [ ] **Step 3: Create `config/settings/dev.py`**

```python
from .base import *  # noqa: F401,F403
from .base import BASE_DIR, INSTALLED_APPS, MIDDLEWARE, env

DEBUG = True

ALLOWED_HOSTS = ['*']

DATABASES = {
    'default': env.db('DATABASE_URL', default=f'sqlite:///{BASE_DIR / "db.sqlite3"}'),
}

EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

INSTALLED_APPS = INSTALLED_APPS + ['debug_toolbar']
MIDDLEWARE = MIDDLEWARE + ['debug_toolbar.middleware.DebugToolbarMiddleware']
INTERNAL_IPS = ['127.0.0.1']
```

- [ ] **Step 4: Create `config/settings/prod.py`**

```python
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
```

- [ ] **Step 5: Verify settings import cleanly (deferred check, run after Task 5 apps exist)**

This step's `manage.py check` will fail until Task 5's app scaffolds exist — note that dependency and come back to run it once Task 5 is done. Once Task 5 is complete:

Run: `python manage.py check --settings=config.settings.dev`
Expected: `System check identified no issues (0 silenced).`

- [ ] **Step 6: Commit**

```bash
git add config/settings/__init__.py config/settings/base.py config/settings/dev.py config/settings/prod.py
git commit -m "Add split settings package (base/dev/prod)"
```

---

### Task 5: Empty domain app scaffolds

**Files:**
- Create: `apps/__init__.py`
- Create: `apps/core/{__init__.py,apps.py,models.py,admin.py,tests/__init__.py}`
- Create: `apps/accounts/{__init__.py,apps.py,models.py,admin.py,tests/__init__.py}`
- Create: `apps/products/{__init__.py,apps.py,models.py,admin.py,tests/__init__.py}`
- Create: `apps/orders/{__init__.py,apps.py,models.py,admin.py,tests/__init__.py}`
- Create: `apps/dashboard/{__init__.py,apps.py,models.py,admin.py,tests/__init__.py}`

**Interfaces:**
- Produces: Django app labels `core`, `accounts`, `products`, `orders`, `dashboard` (derived from `AppConfig.name = 'apps.<name>'`), referenced in `INSTALLED_APPS` (Task 4).

- [ ] **Step 1: Create `apps/__init__.py`** (empty file, makes `apps` a package)

- [ ] **Step 2: Create each app's `__init__.py`, `models.py`, `admin.py`, and `tests/__init__.py` as empty files**

For each of `core`, `accounts`, `products`, `orders`, `dashboard`:
- `apps/<name>/__init__.py` — empty
- `apps/<name>/models.py` — empty
- `apps/<name>/admin.py` — empty
- `apps/<name>/tests/__init__.py` — empty

- [ ] **Step 3: Create `apps/core/apps.py`**

```python
from django.apps import AppConfig


class CoreConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.core'
```

- [ ] **Step 4: Create `apps/accounts/apps.py`**

```python
from django.apps import AppConfig


class AccountsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.accounts'
```

- [ ] **Step 5: Create `apps/products/apps.py`**

```python
from django.apps import AppConfig


class ProductsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.products'
```

- [ ] **Step 6: Create `apps/orders/apps.py`**

```python
from django.apps import AppConfig


class OrdersConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.orders'
```

- [ ] **Step 7: Create `apps/dashboard/apps.py`**

```python
from django.apps import AppConfig


class DashboardConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.dashboard'
```

- [ ] **Step 8: Run the deferred Task 4 Step 5 check now that apps exist**

From a shell with `requirements/dev.txt` installed (see Task 2's venv script):

Run: `python manage.py check --settings=config.settings.dev`
Expected: `System check identified no issues (0 silenced).`

If it fails with `ModuleNotFoundError: No module named 'apps'`, confirm `apps/__init__.py` exists and you're running from the repo root (where `manage.py` lives).

- [ ] **Step 9: Commit**

```bash
git add apps/
git commit -m "Add empty domain app scaffolds (core, accounts, products, orders, dashboard)"
```

---

### Task 6: API package, templates, static directories

**Files:**
- Create: `api/__init__.py`
- Create: `api/urls.py`
- Create: `templates/base.html`
- Create: `static/css/.gitkeep`
- Create: `static/js/.gitkeep`
- Create: `static/images/.gitkeep`

**Interfaces:**
- Consumes: `config.urls` includes `api.urls` under `path('api/', include('api.urls'))` (Task 3).
- Produces: `api.urls.urlpatterns` (empty list now; future API specs append `path('products/', include('api.products.urls'))`-style entries here).

- [ ] **Step 1: Create `api/__init__.py`** (empty file)

- [ ] **Step 2: Create `api/urls.py`**

```python
app_name = 'api'

urlpatterns = []
```

- [ ] **Step 3: Create `templates/base.html`**

```html
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{% block title %}Electronic Shop{% endblock %}</title>
    {% load static %}
    <link rel="stylesheet" href="{% static 'css/main.css' %}">
</head>
<body>
    {% block content %}{% endblock %}
    <script src="{% static 'js/main.js' %}"></script>
</body>
</html>
```

- [ ] **Step 4: Create empty static subdirectories with `.gitkeep`**

```bash
mkdir -p static/css static/js static/images
touch static/css/.gitkeep static/js/.gitkeep static/images/.gitkeep
```

- [ ] **Step 5: Verify URL config loads**

Run: `python manage.py check --settings=config.settings.dev`
Expected: `System check identified no issues (0 silenced).`

- [ ] **Step 6: Commit**

```bash
git add api/ templates/ static/
git commit -m "Add API urls package, base template, and static directories"
```

---

### Task 7: Smoke test and pytest configuration

**Files:**
- Create: `pytest.ini`
- Create: `apps/core/tests/test_smoke.py`

**Interfaces:**
- Consumes: `config.settings.dev` (Task 4), `apps.core` (Task 5).

- [ ] **Step 1: Write the failing test — create `apps/core/tests/test_smoke.py`**

```python
from django.conf import settings


def test_settings_load():
    assert settings.INSTALLED_APPS
    assert 'rest_framework' in settings.INSTALLED_APPS


def test_core_app_installed():
    assert 'apps.core' in settings.INSTALLED_APPS
```

- [ ] **Step 2: Create `pytest.ini`**

```ini
[pytest]
DJANGO_SETTINGS_MODULE = config.settings.dev
python_files = test_*.py
```

- [ ] **Step 3: Run the tests to verify they fail (pytest-django not yet installed/configured in this shell)**

Run: `pytest apps/core/tests/test_smoke.py -v`
Expected: FAIL or ERROR (e.g. `ModuleNotFoundError: No module named 'pytest_django'` or `django.core.exceptions.ImproperlyConfigured`) if the venv from Task 2 hasn't been activated yet. If the venv is already active with `dev.txt` installed, this step should already PASS — that's fine, it means Tasks 1–6 wired things correctly; proceed to Step 4 to confirm.

- [ ] **Step 4: Activate the venv (Task 2 script) and re-run**

Run (PowerShell): `.\scripts\setup_venv.ps1` then `pytest apps/core/tests/test_smoke.py -v`
Expected: `2 passed`

- [ ] **Step 5: Commit**

```bash
git add pytest.ini apps/core/tests/test_smoke.py
git commit -m "Add pytest-django config and settings smoke test"
```

---

### Task 8: GitHub Actions CI/CD workflow

**Files:**
- Create: `.github/workflows/ci-cd.yml`

**Interfaces:**
- Consumes: `requirements/dev.txt` (Task 1), `pytest.ini` (Task 7), `manage.py migrate --check` (Django built-in, works once Task 4/5 settings+apps exist).
- Produces: nothing consumed by later tasks — this is a leaf.

- [ ] **Step 1: Create `.github/workflows/ci-cd.yml`**

```yaml
name: CI/CD

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:16
        env:
          POSTGRES_USER: postgres
          POSTGRES_PASSWORD: postgres
          POSTGRES_DB: ecommerce_electronic_shop
        ports:
          - 5432:5432
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5

    env:
      DJANGO_SETTINGS_MODULE: config.settings.dev
      SECRET_KEY: ci-test-secret-key
      DATABASE_URL: postgres://postgres:postgres@localhost:5432/ecommerce_electronic_shop

    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.12"

      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          pip install -r requirements/dev.txt

      - name: Lint
        run: ruff check .

      - name: Check for missing migrations
        run: python manage.py migrate --check

      - name: Run tests
        run: pytest

  deploy:
    needs: test
    if: github.ref == 'refs/heads/main' && github.event_name == 'push'
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Deploy to Heroku
        uses: akhileshns/heroku-deploy@v3.13.15
        with:
          heroku_api_key: ${{ secrets.HEROKU_API_KEY }}
          heroku_app_name: ${{ secrets.HEROKU_APP_NAME }}
          heroku_email: ${{ secrets.HEROKU_EMAIL }}
```

- [ ] **Step 2: Validate YAML syntax**

Run: `python -c "import yaml, sys; yaml.safe_load(open('.github/workflows/ci-cd.yml')); print('valid yaml')"` (PyYAML ships with most dev environments; if missing, `pip install pyyaml` first)
Expected: `valid yaml`

- [ ] **Step 3: Commit**

```bash
git add .github/workflows/ci-cd.yml
git commit -m "Add GitHub Actions CI/CD workflow (test + Heroku deploy)"
```

Note: `HEROKU_API_KEY`, `HEROKU_APP_NAME`, `HEROKU_EMAIL` must be added as repo secrets (Settings → Secrets and variables → Actions) before the `deploy` job can succeed — this plan does not create the Heroku app itself, only the pipeline that targets it.

---

### Task 9: Housekeeping files (.gitignore, .env.example, Procfile, .python_version, README)

**Files:**
- Create: `.gitignore`
- Create: `.env.example`
- Create: `Procfile`
- Create: `.python_version`
- Create: `README.md`

**Interfaces:**
- Consumes: nothing.
- Produces: `.env.example` is copied to `.env` by the Task 2 scripts and read by `config/settings/base.py`'s `environ.Env.read_env`.

- [ ] **Step 1: Create `.gitignore`**

```
# Python
__pycache__/
*.py[cod]
*.egg-info/

# Virtual environment
.venv/
venv/

# Django
*.log
local_settings.py
db.sqlite3
db.sqlite3-journal
media/
staticfiles/

# Environment
.env

# IDE
.vscode/
.idea/
.DS_Store

# Testing
.pytest_cache/
.coverage
htmlcov/
```

- [ ] **Step 2: Create `.env.example`**

```
DJANGO_SETTINGS_MODULE=config.settings.dev
SECRET_KEY=change-me-in-production
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
DATABASE_URL=postgres://user:password@localhost:5432/ecommerce_electronic_shop
CLOUDINARY_URL=cloudinary://<api_key>:<api_secret>@<cloud_name>
```

- [ ] **Step 3: Create `Procfile`**

```
release: python manage.py migrate
web: gunicorn config.wsgi --log-file -
```

- [ ] **Step 4: Create `.python_version`**

```
3.12.6
```

- [ ] **Step 5: Create `README.md`**

```markdown
# Electronic Shop E-commerce Platform

Django + DRF + PostgreSQL e-commerce platform for an electronic shop, with
a Django Templates storefront and an API-first architecture for future
mobile clients.

## Local setup

1. Copy `.env.example` to `.env` and fill in real values (or let the setup
   script do it for you).
2. Run the setup script for your platform:
   - Windows: `.\scripts\setup_venv.ps1`
   - macOS/Linux: `./scripts/setup_venv.sh`
3. Apply migrations: `python manage.py migrate`
4. Create a superuser: `python manage.py createsuperuser`
5. Run the dev server: `python manage.py runserver`

## Tests

```bash
pytest
```

## Project layout

- `config/` — Django project package (settings, root URLs, WSGI/ASGI).
- `apps/` — domain apps (`core`, `accounts`, `products`, `orders`,
  `dashboard`).
- `api/` — DRF routers/serializers/viewsets per app.
- `templates/`, `static/` — Django Templates storefront assets.
- `docs/superpowers/specs/` and `docs/superpowers/plans/` — design specs
  and implementation plans for each sub-project.

## Deployment

CI/CD runs via GitHub Actions (`.github/workflows/ci-cd.yml`): tests and
lint on every push/PR, auto-deploy to Heroku on push to `main`. Requires
`HEROKU_API_KEY`, `HEROKU_APP_NAME`, `HEROKU_EMAIL` repo secrets.
```

- [ ] **Step 6: Commit**

```bash
git add .gitignore .env.example Procfile .python_version README.md
git commit -m "Add housekeeping files (.gitignore, .env.example, Procfile, .python_version, README)"
```

---

### Task 10: End-to-end scaffold verification

**Files:**
- None created — this task only runs verification commands across the whole scaffold.

**Interfaces:**
- Consumes: everything from Tasks 1–9.

- [ ] **Step 1: Fresh venv bootstrap**

Delete any `.venv` created during earlier tasks' partial testing, then run the real setup script from a clean checkout:

Run (PowerShell): `.\scripts\setup_venv.ps1`
Expected: script completes, prints `Virtual environment ready...`, and creates `.env` from `.env.example`.

- [ ] **Step 2: Django system check against both settings modules**

Run: `python manage.py check --settings=config.settings.dev`
Expected: `System check identified no issues (0 silenced).`

Run: `python manage.py check --settings=config.settings.prod` (requires `SECRET_KEY`, `DATABASE_URL`, `ALLOWED_HOSTS` env vars set — export dummy values first, e.g. `$env:DATABASE_URL="postgres://u:p@localhost:5432/d"; $env:SECRET_KEY="x"; $env:ALLOWED_HOSTS="example.com"`)
Expected: `System check identified no issues (0 silenced).`

- [ ] **Step 3: Migrations run cleanly**

Run: `python manage.py migrate --settings=config.settings.dev`
Expected: applies Django's built-in migrations (`admin`, `auth`, `contenttypes`, `sessions`) with no errors — there are no app-specific migrations yet since Task 5's apps have no models.

- [ ] **Step 4: Full test suite passes**

Run: `pytest`
Expected: `2 passed` (the smoke tests from Task 7).

- [ ] **Step 5: Lint passes**

Run: `ruff check .`
Expected: no errors (or only auto-fixable style nits — run `ruff check . --fix` and re-verify if so).

- [ ] **Step 6: Static file collection works**

Run: `python manage.py collectstatic --settings=config.settings.dev --noinput`
Expected: completes without error, populates `staticfiles/`.

- [ ] **Step 7: Commit any fixes made during verification**

If Steps 1–6 required fixes (typos, missing imports), commit them:

```bash
git add -A
git commit -m "Fix issues found during scaffold verification"
```

If no fixes were needed, skip this step — nothing to commit.
