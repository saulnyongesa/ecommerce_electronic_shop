# Project Scaffolding & Environment Setup — Design

Date: 2026-08-08
Status: Approved

## Context

The full concept (`ecommerce_concept_prompt.txt`) describes a multi-subsystem
e-commerce platform: dynamic branding, a custom dashboard, a media library,
product/order management, 2FA, and CI/CD. That is too large for one spec.
This document scopes only the **first sub-project**: bootstrapping the
repository so later feature work (branding, dashboard, catalog, orders,
auth/2FA) each get their own design + plan cycle on top of a working
skeleton.

Out of scope for this spec: any business logic, models beyond empty app
scaffolds, actual dashboard UI, Cloudinary upload flows, 2FA, delivery
integration, receipts, multi-step forms. Those are future sub-projects.

## Decisions

- **Dependency management:** pip + `requirements/{base,dev,prod}.txt`.
- **Settings:** split settings package (`config/settings/{base,dev,prod}.py`),
  selected via `DJANGO_SETTINGS_MODULE`.
- **Initial apps:** `core`, `accounts`, `products`, `orders`, `dashboard` —
  created empty (just app scaffolding), no models/views/business logic yet.
- **Git:** initialize the repo now; scaffold files land in the initial
  commits.
- **Versions:** Django 5.x, Python 3.12.
- **CI/CD:** GitHub Actions, two jobs — `test` (Postgres service container,
  lint, `migrate --check`, `pytest`) on every push/PR; `deploy` (needs:
  `test`, only on push to `main`) ships to Heroku using repo secrets
  (`HEROKU_API_KEY`, `HEROKU_APP_NAME`, `HEROKU_EMAIL`).
- **Static/media:** Whitenoise for static files and
  `django-cloudinary-storage` for `DEFAULT_FILE_STORAGE`/`MEDIA_URL` wired
  into `prod.py` now via env vars, even though no upload features exist yet —
  so later feature work needs zero new storage configuration.

## Directory Structure

```
ecommerce_electronic_shop/
├── .github/workflows/ci-cd.yml
├── config/
│   ├── settings/{__init__.py,base.py,dev.py,prod.py}
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
├── apps/
│   ├── core/          # shared base models, mixins, utils
│   ├── accounts/       # auth, profile, 2FA (future)
│   ├── products/       # catalog, categories (future)
│   ├── orders/         # cart, checkout, orders (future)
│   └── dashboard/      # custom management UI, replaces /admin (future)
├── api/                 # DRF routers/serializers/viewsets per app
├── templates/            # base.html, includes/
├── static/{css,js,images}/
├── staticfiles/          # collectstatic output (gitignored)
├── media/                # local dev media (gitignored; prod = Cloudinary)
├── requirements/{base.txt,dev.txt,prod.txt}
├── scripts/{setup_venv.ps1,setup_venv.sh}
├── manage.py
├── Procfile
├── .python_version
├── .gitignore
├── README.md
└── .env.example
```

Domain apps stay presentation-agnostic: models/business logic live in
`apps/<name>/`, and DRF serializers/viewsets live under `api/<name>/` so
Django Templates and the API share the same models without app code
depending on DRF directly.

## Settings

`base.py` holds shared config: `INSTALLED_APPS` (`rest_framework`,
`apps.core`, `apps.accounts`, `apps.products`, `apps.orders`,
`apps.dashboard`, `whitenoise`, `cloudinary_storage`, `cloudinary`),
middleware, templates dirs, `django-environ` for env var loading.

`dev.py` extends `base.py`: local Postgres via `DATABASE_URL` env var,
console email backend, `DEBUG=True`, permissive `ALLOWED_HOSTS`.

`prod.py` extends `base.py`: `DATABASE_URL`/`CLOUDINARY_URL`/`SECRET_KEY`
from env, `DEBUG=False`, `ALLOWED_HOSTS` from env, Whitenoise
`STATICFILES_STORAGE`, Cloudinary `DEFAULT_FILE_STORAGE`.

`DJANGO_SETTINGS_MODULE` env var (set in `.env`, Heroku config vars, and CI)
picks the active module — defaults to `config.settings.dev` locally.

## Environment & Dependencies

- `requirements/base.txt`: Django, djangorestframework, psycopg2-binary,
  django-environ, whitenoise, django-cloudinary-storage, cloudinary,
  gunicorn.
- `requirements/dev.txt`: `-r base.txt` + pytest-django, ruff,
  django-debug-toolbar.
- `requirements/prod.txt`: `-r base.txt` only.
- `scripts/setup_venv.ps1` (primary, Windows) and `scripts/setup_venv.sh`
  (portability): create `.venv`, activate, upgrade pip, install `dev.txt`,
  copy `.env.example` → `.env` if missing.

## CI/CD Pipeline

Single workflow `.github/workflows/ci-cd.yml`, two jobs:

- `test`: runs on every push and PR. Spins up a Postgres service container,
  installs `requirements/dev.txt`, runs `ruff check .`,
  `python manage.py migrate --check`, then `pytest`.
- `deploy`: `needs: test`, guarded by
  `if: github.ref == 'refs/heads/main' && github.event_name == 'push'`.
  Deploys to Heroku using repo secrets `HEROKU_API_KEY`, `HEROKU_APP_NAME`,
  `HEROKU_EMAIL`.

## Git & Housekeeping

`.gitignore` covers `.venv/`, `__pycache__/`, `*.pyc`, `.env`,
`staticfiles/`, `media/`, `db.sqlite3`, `.DS_Store`, `*.log`, IDE
directories (`.vscode/`, `.idea/`).

## Testing

No automated tests to write in this sub-project beyond what CI itself
exercises: `python manage.py check`, `migrate --check` against the CI
Postgres service, and a placeholder `pytest` test (e.g.
`apps/core/tests/test_smoke.py::test_settings_load`) so the `test` CI job
has something real to run and fails loudly if settings are misconfigured.

## Error Handling

N/A at this stage — no runtime business logic. The main failure modes are
config errors (missing env vars), which should surface as Django's normal
`ImproperlyConfigured` at startup rather than being caught/suppressed.
