# Dynamic Branding — Design

Date: 2026-08-09
Status: Approved (fast-track, per human partner's explicit instruction to
proceed autonomously through the roadmap without per-step confirmation;
assumptions documented below rather than pre-cleared one by one)

## Context

Second feature sub-project, after the home page. Concept doc requirements
covered here: logo upload auto-converted to favicon + `logo.webp`, editable
company name/bio/contact details, theme selection. The custom management
dashboard (sub-project 3) will eventually give operators a real UI for
editing this; until then, editing happens through Django admin (available
because `DEBUG=True` in dev; production admin-disabling is itself part of
the dashboard sub-project, not this one).

Out of scope here: the dashboard UI itself, theme *customization* beyond a
fixed set of preset choices (concept doc says "select/customize" — presets
now, true customization is a dashboard-sub-project concern), X-Frame-Options
modal embedding (that's a dashboard-forms concern).

## Assumptions

- Singleton pattern implemented manually (`SiteSettings.load()` classmethod,
  `save()` forces `pk=1`) rather than adding a `django-solo` dependency —
  YAGNI, the pattern is ~10 lines.
- Image processing uses Pillow (added to `requirements/base.txt`): favicon
  generated as a 32x32 PNG (not multi-size `.ico`, which needs no extra
  library support in modern browsers via `<link rel="icon" type="image/png">`
  — simpler than an `.ico` encoder), `logo.webp` generated as a
  size-capped (max 512px on the long edge) WEBP re-encode of the uploaded
  logo. Both regenerate whenever `logo` changes (compared by checking if
  the field's underlying file changed on save, not on every save).
- Theme is a `CharField` with a fixed `choices` tuple (`light`, `dark`,
  `blue`) rather than a separate `Theme` model — no per-field customization
  exists yet to justify a relational model.
- `SiteSettings` lives in `apps/core/models.py` (core = shared/base,
  consumed by every template via a context processor) rather than a new
  app.
- A context processor (`apps.core.context_processors.site_settings`)
  injects `site_settings` into every template's context, replacing the
  home-page sub-project's hardcoded "Electronic Shop" strings and
  placeholder contact details in `base.html`.

## Design

**Files:**
- `apps/core/models.py` (modify) — `SiteSettings` model: `company_name`
  (default `"Electronic Shop"`), `bio` (TextField, blank), `tel`,
  `whatsapp`, `email`, `address` (all blank-able CharFields), `logo`
  (ImageField, upload_to `branding/`, blank), `favicon` (ImageField,
  upload_to `branding/`, blank, auto-generated — not user-editable),
  `logo_webp` (ImageField, upload_to `branding/`, blank, auto-generated),
  `theme` (CharField, choices, default `"light"`). `load()` classmethod
  returns `pk=1`, creating a default row if absent. `save()` forces
  `pk=1` and, if `logo` changed, regenerates `favicon`/`logo_webp` via
  Pillow before the parent `save()` writes to DB.
- `apps/core/migrations/0001_initial.py` (new, via `makemigrations`).
- `apps/core/context_processors.py` (new) — `site_settings(request)`
  returns `{'site_settings': SiteSettings.load()}`.
- `config/settings/base.py` (modify) — add the context processor to
  `TEMPLATES[0]['OPTIONS']['context_processors']`.
- `apps/core/admin.py` (modify) — register `SiteSettings`; override
  `has_add_permission` to return `False` once a row exists (enforces the
  singleton at the admin UI level too); make `favicon`/`logo_webp`
  readonly (system-generated, not user-editable directly).
- `templates/base.html` (modify) — brand name, footer contact block, and
  a `<link rel="icon">` all read from `site_settings` with fallbacks
  matching the current hardcoded placeholder values (so nothing breaks if
  the singleton hasn't been configured yet).
- `apps/core/tests/test_models.py` (new) — `SiteSettings.load()` creates a
  singleton with defaults; saving a second `SiteSettings()` call still
  resolves to the same `pk=1` row; uploading a logo generates
  `favicon`/`logo_webp` files.
- `apps/core/tests/test_context_processors.py` (new) — the processor
  returns a `site_settings` key wrapping the loaded singleton.

**Data flow:** `SiteSettings.load()` is called once per request by the
context processor (Django doesn't cache context processor results across
requests by default — acceptable for scaffold scope; caching is a
follow-up if profiling ever shows it matters, not a day-one concern).

**Testing:** `@pytest.mark.django_db` for model/context-processor tests
(now confirmed working after the Django 5.0→5.2 fix). Logo upload tests
use `django.core.files.uploadedfile.SimpleUploadedFile` wrapping an
in-memory Pillow-generated PNG, with `MEDIA_ROOT` overridden to a pytest
`tmp_path` via `override_settings` so test runs don't write into the real
`media/` directory.

**Error handling:** If Pillow can't process an uploaded file (corrupt
image), let the `UnidentifiedImageError` propagate — Django's model
`ImageField` already validates image-ness at the form/clean layer before
`save()` runs in the normal (admin) path, so this is a defensive last
resort, not the primary validation path.
