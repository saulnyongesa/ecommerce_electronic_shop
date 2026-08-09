# Finish the System — Design

Date: 2026-08-09
Status: Approved (fast-track, per human partner's explicit instruction)

## Context

A large batch covering: M-Pesa payment / checkout completion, cart-login
flow, category deletion safety, catalog performance (views/stats/
pagination/404/indexing/caching), promotions banner, dashboard UX
(modals/settings submenu/colors), user management, and dashboard filters.
Tracked as 8 units (tasks #31-38), executed and committed independently
in priority order (payment/checkout first, per the human partner's own
framing of "finish the system, finish checkout").

## Assumptions

**M-Pesa (#31):**
- Real Safaricom Daraja API client (OAuth token, STK Push, callback
  parsing) — not a fake/simulated payment flow. No real credentials
  exist in this environment, so it's built against the documented Daraja
  contract and tested with mocked HTTP calls (`unittest.mock`), not live
  network calls.
- `MPESA_ENVIRONMENT` (`sandbox` default, `production` selects the live
  API base URL), `MPESA_CONSUMER_KEY`, `MPESA_CONSUMER_SECRET`,
  `MPESA_SHORTCODE`, `MPESA_PASSKEY`, `MPESA_CALLBACK_URL` — all env-only,
  matching the existing Cloudinary/SMTP pattern. Nothing hardcoded.
- `SiteSettings.mpesa_enabled` (default `False`) is the dashboard toggle
  the human partner asked for — independent of whether env credentials
  exist, so an operator can disable M-Pesa without touching deploy config.
  Checkout only offers M-Pesa as a payment option when both
  `mpesa_enabled` is true AND `MpesaClient.is_configured()` (all five env
  vars present).
- `Order` gains `payment_method` (`cash_on_delivery` default | `mpesa`),
  `payment_status` (`pending` default | `paid` | `failed`),
  `mpesa_checkout_request_id`, `mpesa_receipt_number`. Cash-on-delivery
  orders behave exactly as the existing orders sub-project already built
  (no behavior change there). M-Pesa orders go to a payment-pending page
  after checkout instead of straight to the receipt, polling
  `payment_status` the same way the dashboard's live-stats polling
  already works (reused pattern, not a new one).
- The callback endpoint (`orders:mpesa_callback`) is CSRF-exempt (Safaricom
  can't supply a Django CSRF token) but does nothing more privileged than
  updating one order's payment fields by `CheckoutRequestID` — no auth
  bypass elsewhere.

**Checkout login (#32):** `AccountLoginView.get_success_url()` was
hardcoded to `accounts:profile`, silently ignoring Django's standard
`?next=` redirect-target convention. Fixed to check
`self.get_redirect_url()` first — this is a real bug fix, not new
behavior grafted on. The checkout page adds a "Log in" prompt linking to
`accounts:login?next=/cart/`, matching "return them to cart" literally.

**Category deletion (#33):** `CategoryDeleteView` blocks deletion outright
if `category.products.exists()`, redirecting to a new
`category_delete_blocked` page listing every product in that category
with two per-item actions (reassign to a different category via a select
+ submit, or unpublish — set `is_active=False` — without deleting the
product). Once the category is empty, the normal delete proceeds. This
matches "ask user to delete the items first... include swap new category,
or proceed to delete and unpublish." Product create/edit form's category
field gets a "+ New category" affordance that opens the existing
`CategoryCreateView` in the dashboard's modal-iframe (already built),
refreshing the category dropdown on success rather than reloading the
whole form.

**Catalog performance (#34):**
- `ProductView` model (`product`, nullable `user`, `session_key`, `viewed_on`
  date) — a unique-together on `(product, user_or_session, viewed_on)`
  is what "avoid recording duplicate views if user views the item more
  than once in a day" means concretely: one row per product per
  viewer-identity per calendar day, `get_or_create`d on every product
  detail view.
- "Most purchased" comes from `OrderItem` (`quantity` summed, grouped by
  `product`) — no new model needed, it's already the source of truth.
- Pagination: Django's built-in `django.core.paginator.Paginator` on
  category listing and dashboard product/order lists — 24 items/page on
  the storefront, 25 on dashboard tables. No new dependency.
- Custom 404: `templates/404.html` (Django's convention, wired by
  `handler404` only actually firing when `DEBUG=False` — verified via the
  prod settings check, not just assumed) with the category list below the
  "not found" message, reusing the existing `nav_categories` context
  processor rather than a new query.
- Indexes: `db_index=True` on `Product.slug` (already unique, but explicit
  since it's the primary lookup path), `Product.is_active`,
  `Product.created_at`, `Category.slug` (also already unique),
  `ProductView.viewed_on`, `Order.status`, `Order.customer_email` — the
  fields actually filtered/ordered by in hot-path queries, not a blanket
  index-everything pass.
- Caching: `django.core.cache` (already configured, LocMemCache default)
  caches each product detail page's queryset for a short TTL (5 minutes),
  keyed by product slug, invalidated (`cache.delete`) on save from the
  dashboard product form — "cache memory to store items user visits
  regularly, and swap if user changes" maps to: cache what's being read
  a lot, bust the cache the moment a write happens, rather than a
  time-only expiry with stale data risk.

**Promotions (#35):** `Promotion` model (title, description, image,
`link_url`, `start_at`, `end_at`, `is_active`) editable in the dashboard.
Home page shows the current active promotion (`is_active=True` and within
`start_at`/`end_at`) in the hero banner spot; when none is active, the
hero falls back to a CTA reading "Browse Most Viewed" /
"Browse Best Sellers" linking to a new `products:most_viewed` /
`products:best_sellers` view built on the same aggregation from #34 — the
fallback and the stats feature share one query, not two.

**Dashboard UX (#36):**
- Add/edit forms stay full-page by default (matches how Product/Category
  forms already work) with an explicit "Quick edit" icon next to each
  list-row's "Edit" link that opens the same form URL in the existing
  modal-iframe pattern instead — literal reading of "left opened unless
  user wants, he can click and open a form in a modal."
- Delete confirmations become a real Bootstrap modal (reusable, one modal
  markup block driven by `data-confirm-delete-url`/`data-confirm-delete-name`
  attributes on each delete button) instead of the current `onsubmit="return
  confirm(...)"` browser-native dialogs — the "up modal" the human partner
  asked for.
- Settings submenu: `dashboard/settings/` becomes a section with
  sub-pages — General (existing `SiteSettingsForm` fields minus
  appearance), Payments (mpesa_enabled + read-only display of which env
  vars are set, never their values), Appearance (new color fields).
- Color customization: `SiteSettings` gains `menu_color`, `footer_color`,
  `button_color` (hex `CharField`s, sensible brand-green defaults matching
  what's already hardcoded in `main.css`). `base.html` emits a small
  `<style>` block with CSS custom-property overrides
  (`--brand-primary`, etc.) sourced from these fields when set, instead of
  editing `main.css` per-deployment — the existing CSS variable system
  from the redesign already supports this, this just makes the variables
  operator-editable rather than fixed.

**User management (#37):** Dashboard section listing `auth.User` (search
by username/email, filter by staff/active), with create (staff-only new
accounts — customer self-registration stays on the public
`accounts:register` flow, unchanged), edit (name/email/is_active/is_staff),
and deactivate (soft — `is_active=False`, never hard-delete a user with
order history, since `Order.user` is `SET_NULL` but deleting the account
would still be destructive of their profile/order-linkage for no benefit).

**Dashboard filters (#38):** Query-string-driven filters
(`?category=<slug>&status=<active|inactive>` for products,
`?status=<order-status>` for orders, `?q=<search>` for users) — plain
`GET` forms submitting to the same list view, no JS framework, consistent
with every other dashboard screen built so far.

## Testing

Every unit gets its own test file(s) under the owning app, `@pytest.mark.django_db`
throughout, following the same TDD-then-verify-live rhythm as every prior
sub-project in this project. M-Pesa's HTTP calls are mocked
(`unittest.mock.patch('requests.post', ...)` etc.) — no real network
calls, no real credentials needed to test the client logic.
