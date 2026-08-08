# Custom Management Dashboard — Design

Date: 2026-08-09
Status: Approved (fast-track, per human partner's explicit instruction)

## Context

Third feature sub-project. Concept doc requirements covered here: forced
superuser setup on first run, disabling Django's default admin when
`DEBUG=False` in favor of a custom dashboard, modal-based edit/upload
forms via X-Frame-Options, tooltips on management actions, and a
lightweight notification system for Django messages.

Scope for *this* pass: the dashboard shell (layout, auth, first-run setup,
modal/toast infrastructure) plus wiring the one real feature that already
exists — editing `SiteSettings` (branding). Product/order/customer
management screens are NOT built here; each later sub-project
(catalog/orders/profile) adds its own dashboard section reusing this
shell, the same way this sub-project reuses `SiteSettings` from branding.

## Assumptions

- Forced superuser setup is a middleware (`ForceSuperuserSetupMiddleware`)
  that redirects every request to `dashboard:setup` when
  `User.objects.filter(is_superuser=True)` is empty, except the setup URL
  itself and static/media paths (so CSS/JS still load on the setup page).
  Once a superuser exists, the setup URL itself redirects away — it's a
  one-time gate, not a permanent alternate signup form.
- Admin lockdown: `config/urls.py`'s `admin/` pattern is now conditional
  on `settings.DEBUG` (same pattern already used for `debug_toolbar`'s
  URLs) — in production the path 404s instead of resolving.
- Modal forms use the concept doc's explicitly named technique
  (X-Frame-Options), not an AJAX-fragment-swap alternative: a Bootstrap
  modal embeds an `<iframe>` pointing at the same-origin form URL.
  `X_FRAME_OPTIONS = 'SAMEORIGIN'` is set globally (the site never needs
  cross-origin framing, so this doesn't weaken clickjacking protection
  beyond what the concept doc itself asks for). On successful save, the
  form view renders a tiny success page that does
  `window.parent.postMessage('dashboard:formSuccess', window.location.origin)`
  instead of redirecting (a redirect would just navigate the iframe, not
  close the modal) — the dashboard JS listens for that message, closes
  the modal, and reloads the page to reflect changes.
- Django messages render as Bootstrap toasts, auto-shown on page load via
  `static/js/dashboard.js` — satisfies "lightweight modal system for
  Django messages."
- Tooltips: dashboard action buttons get `title` + `data-bs-toggle`
  attributes; `dashboard.js` initializes Bootstrap's tooltip component
  globally on page load.
- Dashboard has its own base template (`dashboard/base_dashboard.html`,
  sidebar layout) separate from the public storefront's `base.html` —
  different audience, different chrome, would be artificial to force them
  to share a layout.

## Design

**Files:**
- `apps/dashboard/middleware.py` (new) — `ForceSuperuserSetupMiddleware`.
- `apps/dashboard/forms.py` (new) — `FirstSuperuserForm` (extends
  `UserCreationForm`, adds required `email`), `SiteSettingsForm`
  (ModelForm for `apps.core.models.SiteSettings`, excludes the
  auto-generated `favicon`/`logo_webp` fields).
- `apps/dashboard/views.py` (new) — `SetupSuperuserView` (redirects away
  if a superuser already exists), `DashboardLoginView` (subclasses
  Django's `LoginView`), `DashboardLogoutView`, `DashboardHomeView`
  (`staff_member_required`), `BrandingEditView` (`staff_member_required`,
  renders the iframe-embeddable form, posts via the success-postMessage
  pattern above).
- `apps/dashboard/urls.py` (new) — `app_name = 'dashboard'`; `setup/`,
  `login/`, `logout/`, `` (home), `branding/`.
- `config/urls.py` (modify) — `path('dashboard/',
  include('apps.dashboard.urls'))`; `admin/` pattern wrapped in
  `if settings.DEBUG:`.
- `config/settings/base.py` (modify) — add
  `apps.dashboard.middleware.ForceSuperuserSetupMiddleware` to
  `MIDDLEWARE` (after `AuthenticationMiddleware`, since it needs
  `request.user`); add `X_FRAME_OPTIONS = 'SAMEORIGIN'`; add
  `LOGIN_URL = 'dashboard:login'`.
- `templates/dashboard/base_dashboard.html` (new) — sidebar shell, toast
  container, modal container, loads `dashboard.js`.
- `templates/dashboard/setup.html`, `login.html`, `home.html` (new).
- `templates/dashboard/branding_form.html` (new) — the iframe-embedded
  form, intentionally minimal chrome (no sidebar — it's meant to render
  inside a modal's iframe).
- `templates/dashboard/_form_success.html` (new) — the postMessage relay
  page.
- `static/js/dashboard.js` (new) — modal-open-by-iframe wiring,
  postMessage listener, toast auto-show, tooltip init.
- `apps/dashboard/tests/test_middleware.py`,
  `apps/dashboard/tests/test_views.py` (new).

**Data flow:** `ForceSuperuserSetupMiddleware` runs early (after auth
middleware) and short-circuits with a redirect before any view executes,
whenever no superuser exists. `BrandingEditView` reuses
`SiteSettings.load()`/`SiteSettingsForm` from the branding sub-project —
no duplication of the singleton logic.

**Testing:** Middleware tested directly (construct request, call
`get_response`, assert redirect vs. pass-through) rather than through the
full URL stack, since that's the unit the logic actually lives in. Views
tested via Django test client with `django_db`; a session-authenticated
staff user fixture covers the `staff_member_required` paths. Admin
lockdown under `DEBUG=False` is verified manually (the URL conditional is
import-time coupled to `settings.DEBUG`, not practically unit-testable
without reloading `config.urls`, which is high-effort for low value) —
covered instead by an explicit manual `runserver --settings=config.settings.prod`
check as part of this task's verification, same as Task 10 did for the
scaffold.

**Error handling:** `FirstSuperuserForm`/`SiteSettingsForm` validation
errors render inline (standard Django form error display) — no custom
error handling needed beyond what Django's forms already provide.
