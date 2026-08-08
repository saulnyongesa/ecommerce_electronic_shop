# Email System & Notifications — Design

Date: 2026-08-09
Status: Approved (fast-track, per human partner's explicit instruction)

## Context

Seventh feature sub-project, per the human partner's roadmap ("email
system/notifications"). The Django-messages notification piece (toasts
for dashboard actions) was already built as part of the dashboard
sub-project. What's left, and what this sub-project actually covers, is
the **email system**: real transactional emails at order lifecycle
events, plus password reset (a real gap — nothing let a customer recover
a forgotten password after the profile sub-project added accounts).

## Assumptions

- Three order lifecycle emails: **order confirmation** (sent from
  `checkout()` right after an order is created), **status update** (sent
  from the dashboard's `OrderDetailView` after a staff status change),
  and **cancellation/refund confirmation** (sent from `order_cancel()`).
  No shipment-tracking-webhook-triggered emails — there's no real
  delivery provider to receive webhooks from (the delivery hook is still
  `MockDeliveryProvider`).
- Plain-text email templates only, not HTML — matches the receipt page's
  own "HTML is for the browser, email is plain text" precedent from the
  orders sub-project, and avoids the added surface area of inlined-CSS
  HTML email templates for content this simple (an order summary and a
  status line). The sending helper supports an HTML alternative if a
  `.html` template exists alongside the `.txt` one, so upgrading a single
  email later doesn't require touching the sender.
- `DEFAULT_FROM_EMAIL` is a new env-driven setting (`env('DEFAULT_FROM_EMAIL',
  default='noreply@example.com')`), not sourced from `SiteSettings` — the
  From address is infrastructure config (needs to match whatever mail
  relay auth is configured), not a business setting an operator edits in
  the branding form. `SiteSettings.company_name` still appears in email
  *bodies* for signing off.
- Email backend: already `console` in dev (scaffold), nothing to add
  there. Production SMTP settings (`EMAIL_HOST`, `EMAIL_PORT`,
  `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`) are added to
  `prod.py` reading from env, matching the existing `CLOUDINARY_*` env-var
  pattern — no real SMTP credentials exist, so these default to empty/off
  until an operator configures them.
- **Password reset** uses Django's built-in `PasswordReset*View` classes
  wired under the `accounts:` namespace with storefront-styled templates,
  rather than a hand-rolled flow — Django's implementation already
  handles the security-sensitive parts (token generation/expiry, timing-safe
  comparison) correctly; reimplementing it would be needless risk for zero
  benefit.

## Design

**Files:**
- `apps/core/emails.py` (new) — `send_templated_email(to_email, subject,
  template_base, context)`: renders `{template_base}.txt` (required) and
  `{template_base}.html` (optional, attached as an alternative if
  present), sends via `EmailMultiAlternatives`.
- `apps/orders/emails.py` (new) — `send_order_confirmation_email(order)`,
  `send_order_status_update_email(order)`,
  `send_order_cancellation_email(order)`, each building a context of
  `{order, site_settings}` and calling `send_templated_email`.
- `apps/orders/views.py` (modify) — `checkout()` calls
  `send_order_confirmation_email` after the order is fully built (after
  delivery provider assignment, so the email can include a tracking
  number); `order_cancel()` calls `send_order_cancellation_email` after
  the refund is computed and status set.
- `apps/dashboard/views.py` (modify) — `OrderDetailView.post` calls
  `send_order_status_update_email` after a successful status change.
- `templates/emails/order_confirmation.txt`,
  `order_status_update.txt`, `order_cancellation.txt` (new).
- `config/settings/base.py` (modify) — `DEFAULT_FROM_EMAIL` env var.
- `config/settings/prod.py` (modify) — `EMAIL_HOST`/`EMAIL_PORT`/
  `EMAIL_HOST_USER`/`EMAIL_HOST_PASSWORD`/`EMAIL_USE_TLS` env vars.
- `apps/accounts/urls.py` (modify) — `password-reset/`,
  `password-reset/done/`, `password-reset/<uidb64>/<token>/`,
  `password-reset/complete/`, using Django's built-in views with
  storefront templates.
- `templates/accounts/password_reset_form.html`,
  `password_reset_done.html`, `password_reset_confirm.html`,
  `password_reset_complete.html` (new).
- `templates/accounts/password_reset_email.txt`,
  `password_reset_subject.txt` (new, Django's built-in
  `PasswordResetView` looks for these by convention).
- `templates/accounts/login.html` (modify) — "Forgot password?" link.
- Tests: `apps/orders/tests/test_emails.py`,
  `apps/accounts/tests/test_password_reset.py`.

**Data flow:** Each order-lifecycle view stays the single place that
decides *when* to send; `apps/orders/emails.py` stays the single place
that decides *what* the email says. No view builds email content
directly.

**Testing:** Django's test runner overrides `EMAIL_BACKEND` to
`locmem` automatically, populating `django.core.mail.outbox` — tests
assert against that list (recipient, subject substring, body substring)
rather than mocking. Password reset test exercises the full real flow:
request reset -> pull the reset link out of `mail.outbox[0].body` via
regex -> follow it -> submit a new password -> log in with the new
password.

**Error handling:** `send_templated_email` lets `send()` raise on real
failures (e.g. a misconfigured SMTP backend in prod) rather than
swallowing errors — a silently-failed order confirmation email is worse
than a loud one, and the order itself is already committed to the
database regardless of email delivery success.
