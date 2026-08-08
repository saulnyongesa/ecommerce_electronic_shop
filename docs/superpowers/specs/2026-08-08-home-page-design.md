# Home Page — Design

Date: 2026-08-08
Status: Approved (fast-track — human partner asked to proceed autonomously
through the full feature roadmap without per-step confirmation; assumptions
below are documented for later review rather than pre-cleared one by one)

## Context

Second sub-project after scaffolding. First of the roadmap ordering the
human partner gave: home page → branding → dashboard → catalog → orders →
profile → email/notifications → 2FA. The catalog sub-project (real
Product/Category models) hasn't been built yet, so the home page ships
with static placeholder content for categories and featured products. It
gets wired to real data as part of the catalog sub-project.

Out of scope: dynamic branding (logo/theme — sub-project 2), real product
data, cart/login functionality (accounts/orders are empty apps still).

## Assumptions (undocumented in the original concept, decided here)

- Bootstrap 5 is pulled via CDN `<link>`/`<script>` tags rather than
  vendored, for scaffold-speed. Can be swapped for a vendored copy later
  if offline/CSP requirements demand it.
- The view lives in `apps/core` (not a new `storefront` app) since `core`
  is explicitly the shared/base app and the home page isn't product data
  yet.
- Cart/Login nav links are plain `<a href="#">` placeholders (not
  `{% url %}` tags) since `accounts`/`orders` have no URLs yet — using
  `{% url %}` against nonexistent names would raise `NoReverseMatch` and
  break every page that extends `base.html`. These become real links when
  the accounts/orders sub-projects add their URLs.
- Categories shown (Phones, Computers, Spare Parts, Accessories) match the
  concept doc's examples; hardcoded as static tiles for now.

## Design

**Files:**
- `apps/core/views.py` (new) — `home(request)` function-based view,
  renders `home.html` with a static context dict (`categories`,
  `featured_products` placeholders).
- `apps/core/urls.py` (new) — `app_name` not needed (this is the root
  site, not a namespaced app); just `urlpatterns = [path('', views.home,
  name='home')]`.
- `config/urls.py` (modify) — `path('', include('apps.core.urls'))` added
  above the `admin/`/`api/` patterns.
- `templates/home.html` (new) — extends `base.html`, defines
  `{% block content %}`.
- `templates/base.html` (modify) — add Bootstrap 5 CDN `<link>` in
  `<head>` and CDN bundle `<script>` before `</body>` (before the existing
  `static/js/main.js` include), add a shared navbar/footer so every future
  page inherits them without duplication.
- `static/css/main.css` (modify) — hero/category-tile/product-card styles
  layered on top of Bootstrap.
- `apps/core/tests/test_views.py` (new) — `test_home_page_loads`: GET `/`
  returns 200; `test_home_page_shows_categories`: response contains
  "Phones", "Computers", "Spare Parts".

**Data flow:** No database queries yet — `home()` passes hardcoded
dicts/lists as context. Template loops over them the same way it will
loop over real querysets once catalog models exist, so swapping in real
data later is a context-value change, not a template rewrite.

**Testing:** Django test client via pytest-django (already configured).
Two tests as above; no fixtures needed since there's no database data
being asserted on beyond static context.

**Error handling:** None needed — no user input, no external calls.
