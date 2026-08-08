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

The `Procfile` pins `DJANGO_SETTINGS_MODULE=config.settings.prod` for the
`release` and `web` process types, but as defense-in-depth (and so one-off
dynos like `heroku run ...` also get prod settings) also set it as a Heroku
config var: `heroku config:set DJANGO_SETTINGS_MODULE=config.settings.prod`.
