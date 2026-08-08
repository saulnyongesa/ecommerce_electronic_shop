# Customer Profile — Design

Date: 2026-08-09
Status: Approved (fast-track, per human partner's explicit instruction)

## Context

Sixth feature sub-project. Concept doc requirement: "User-specific carts,
order history, and 2FA management (default False)." The orders
sub-project already built guest checkout with `Order.user` and
`Cart.user` as nullable FKs specifically so this sub-project could add
real accounts without reworking those models — this pass wires up
registration/login/profile on top of what's already there.

Out of scope: the actual 2FA verification mechanism (TOTP setup, backup
codes, enforcement at login) — that's sub-project 8, explicitly next
after this one. This sub-project only adds the `two_fa_enabled` flag the
concept doc calls out as a profile-level setting, visibly present but
disabled with a "coming soon" label until the 2FA sub-project builds the
real flow. Shipping a toggle that silently does nothing if flipped "on"
would be misleading; disabling it until it's real is the honest choice.

## Assumptions

- `Profile` is a `OneToOneField` to `auth.User` (not a custom user model —
  swapping Django's `AUTH_USER_MODEL` this deep into the project would
  require touching every existing FK to `User` across `core`, `dashboard`,
  and `orders`; a profile extension table is the standard, lower-risk
  Django pattern for adding fields to users). Fields: `phone`, `address`,
  `two_fa_enabled` (default `False`, matching the concept doc exactly).
- Registration creates a plain customer account (`is_staff=False`,
  `is_superuser=False`) — distinct from `dashboard:setup`'s first-run
  superuser flow and unrelated to it. A customer registering is never
  granted dashboard access.
- Separate login for customers vs. staff: `dashboard:login` already
  exists and is staff-oriented (dashboard chrome, `staff_member_required`
  gate). This sub-project adds `accounts:login` with storefront chrome
  for customers. The navbar's "Account" icon (which incorrectly pointed
  at the staff login since the dashboard sub-project, since no customer
  login existed yet) now correctly points at `accounts:login`.
- **Cart merge on login:** if an anonymous session cart has items when a
  customer logs in or registers, its items are merged into their
  user-linked cart (quantities added for matching products) rather than
  silently discarded — a real usability bug in a lot of e-commerce sites
  that's cheap to avoid here since both cart shapes already exist.
- Profile edit form covers `User.first_name`/`last_name` plus
  `Profile.phone`/`address` in one form (customers don't think of "my
  account" as two separate objects).

## Design

**Files:**
- `apps/accounts/models.py` (modify) — `Profile` model.
- `apps/accounts/migrations/0001_initial.py` (new).
- `apps/accounts/forms.py` (new) — `RegistrationForm` (extends
  `UserCreationForm`, required email), `ProfileForm` (spans
  `User`+`Profile` fields).
- `apps/accounts/views.py` (new) — `RegisterView`, `AccountLoginView`
  (subclasses `LoginView`), `AccountLogoutView`, `ProfileView`
  (login_required, GET shows profile + order history, POST updates
  profile).
- `apps/accounts/urls.py` (new) — `register/`, `login/`, `logout/`,
  `profile/`.
- `apps/accounts/admin.py` (modify) — register `Profile`.
- `config/urls.py` (modify) — mount `apps.accounts.urls` under
  `account/`.
- `apps/orders/cart.py` (modify) — `merge_session_cart_into_user_cart(request, user)`,
  called from the two post-login paths.
- `templates/accounts/register.html`, `login.html`, `profile.html` (new,
  storefront chrome via `base.html`).
- `templates/base.html` (modify) — "Account" icon points at
  `accounts:login` when anonymous, `accounts:profile` + a "Log out" link
  when authenticated.
- Tests: `apps/accounts/tests/test_models.py`, `test_views.py`;
  `apps/orders/tests/test_cart.py` (modify, add merge-on-login cases).

**Data flow:** `RegisterView`/`AccountLoginView` both call
`merge_session_cart_into_user_cart` right after `django.contrib.auth.login()`
succeeds, before redirecting — the same merge logic serves both entry
points instead of being duplicated. `ProfileView`'s order history reuses
the existing `Order` model with no new query surface:
`Order.objects.filter(user=request.user)`.

**Testing:** `@pytest.mark.django_db` throughout. Merge test: build an
anonymous cart via the test client (unauthenticated `add_to_cart`), then
log in and assert the item appears on the now-authenticated user's cart
and the orphaned anonymous cart is gone. Registration test asserts
`is_staff`/`is_superuser` are both `False` (guards against ever
accidentally reusing `FirstSuperuserForm`'s elevation logic here).

**Error handling:** `RegistrationForm` relies on `UserCreationForm`'s
existing username/password validation; no custom error handling beyond
standard Django form error display.
