# Product Catalog — Design

Date: 2026-08-09
Status: Approved (fast-track, per human partner's explicit instruction)

## Context

Fourth feature sub-project. Concept doc requirements covered here:
categories (Phones, Computers, Spare Parts, etc.), unique non-sequential
product identifiers (avoiding DB auto-IDs for security), and exposing
catalog functionality via DRF for future mobile clients. This is also
where the home page's hardcoded placeholder categories/products
(sub-project 1) get replaced with real data.

Out of scope here: a custom dashboard CRUD UI for products/categories
(Django admin covers editing for now, same pattern as branding before the
dashboard shell existed for it — building full product-management screens
with image upload flows is a large enough unit to be its own follow-up,
not bundled into "add the models and public pages"), cart/checkout
(orders sub-project), product reviews/ratings (never mentioned in the
concept doc — not invented here).

## Assumptions

- Non-sequential IDs are implemented as a UUID **primary key**
  (`id = models.UUIDField(primary_key=True, default=uuid.uuid4,
  editable=False)`) on `Product`, rather than keeping a sequential PK plus
  a separate public UUID field — one field, one lookup path, no risk of
  a view accidentally using the sequential one. `Category` keeps a normal
  `BigAutoField` PK: the concept doc's security concern is specifically
  about *product* identifiers (enumerating `/product/1`, `/product/2`,
  etc. to scrape a catalog or guess unpublished items), and categories are
  looked up by slug in URLs anyway, so a sequential category PK carries
  none of that risk — adding UUIDs there too would be YAGNI.
- `Product.slug` auto-generates from `name` on save if blank, with a
  short random suffix appended on collision (handles duplicate product
  names without erroring).
- Both `Category` and `Product` are registered in Django admin (mirrors
  how `SiteSettings` was handled before the dashboard shell existed for
  it) — real dashboard CRUD screens are a follow-up, not built here.
- A data migration seeds the four categories the home page already
  displays (Phones, Computers, Spare Parts, Accessories) so the site has
  real category data immediately, without needing dashboard CRUD to exist
  first.
- `apps/core/views.py::home` is updated to query real `Category`/`Product`
  data (active products only, newest first, capped at 4) instead of the
  hardcoded placeholder lists from the home-page sub-project. Empty
  states (no products yet) render gracefully — the featured-products
  section just shows nothing rather than erroring.
- DRF: relies on the scaffold's already-configured global
  `IsAuthenticatedOrReadOnly` permission class rather than adding
  catalog-specific permission logic — reads are public (needed for
  browsing), writes require auth. A `ModelViewSet` (not `ReadOnlyModelViewSet`)
  is used so authenticated write access is available for the future
  mobile app management flows the concept doc mentions, without a second
  endpoint set later.

## Design

**Files:**
- `apps/products/models.py` (modify) — `Category` (name, slug, icon),
  `Product` (UUID pk, name, slug, category FK, description, price,
  stock_quantity, image, is_active, created_at, updated_at).
- `apps/products/migrations/0001_initial.py`,
  `0002_seed_categories.py` (new, via `makemigrations` + a hand-written
  `RunPython` data migration).
- `apps/products/admin.py` (modify) — register both models.
- `apps/products/views.py` (new) — `category_list`, `category_detail`,
  `product_detail` (public, function-based, matching `apps/core/views.py`'s
  existing style).
- `apps/products/urls.py` (new) — `categories/`, `categories/<slug>/`,
  `products/<slug>/`.
- `config/urls.py` (modify) — mount `apps.products.urls` under `shop/`.
- `apps/core/views.py` (modify) — `home()` queries real data.
- `templates/products/category_list.html`, `category_detail.html`,
  `product_detail.html` (new, extend `base.html`).
- `templates/home.html` (modify) — category tile links point at real
  category URLs now instead of `#`; featured-product cards show a real
  thumbnail when present.
- `api/products/serializers.py`, `api/products/views.py`,
  `api/products/urls.py` (new) — `CategorySerializer`,
  `ProductSerializer`, `CategoryViewSet`, `ProductViewSet` (both
  `ModelViewSet`), router-based urls.
- `api/urls.py` (modify) — include `api.products.urls`.
- `apps/products/tests/test_models.py`,
  `apps/products/tests/test_views.py` (new).
- `apps/core/tests/test_views.py` (modify) — update assertions for
  real (seeded) category names instead of hardcoded placeholder content,
  and cover the empty/populated featured-products states.
- API tests: `api/products/tests/test_api.py` (new) — since `api/` had no
  test scaffolding yet, this is the first test file there;
  `api/products/tests/__init__.py` too.

**Data flow:** Public storefront views (`apps/products/views.py`) and the
DRF viewsets both read from the same `Category`/`Product` models — no
duplicated query logic, consistent with the scaffold's API-first
architecture (templates and API share models, DRF stays in `api/`).

**Testing:** `@pytest.mark.django_db` throughout (confirmed working since
the Django 5.2 fix). Slug auto-generation and collision handling get a
dedicated test (`test_duplicate_name_gets_unique_slug`). UUID pk gets a
direct assertion (`isinstance(product.pk, uuid.UUID)`) plus a test that
two products never collide. API tests use DRF's `APIClient` (already
available via `djangorestframework` in the venv) to check list/retrieve
responses and that unauthenticated write attempts are rejected (`403`),
per the `IsAuthenticatedOrReadOnly` permission already configured.

**Error handling:** `product_detail`/`category_detail` use Django's
`get_object_or_404` — no custom 404 handling needed, matches Django
convention already used implicitly elsewhere in the scaffold.
