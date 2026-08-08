# Orders — Design

Date: 2026-08-09
Status: Approved (fast-track, per human partner's explicit instruction)

## Context

Fifth feature sub-project. Concept doc requirements covered here: cart,
checkout, delivery integration hooks (e.g. G4S), automated receipt
generation, order status tracking, and cancellation/refund logic with a
transaction fee deduction.

**Dependency note:** the concept doc ties carts to "Customer Profile"
(sub-project 6, not yet built). To avoid a circular dependency (orders
needs profile, profile's "order history" needs orders), this sub-project
ships **guest checkout**: carts are session-based (or tied to the
existing `auth.User` if someone happens to be logged in — dashboard staff
accounts already exist), and checkout collects contact/shipping details
directly on the order rather than requiring a registered account. The
profile sub-project later adds registration/login for customers and a
"my orders" view filtered by `user`, reusing these same models — no
rework, just an additive `user` FK that's already present.

## Assumptions

- **Delivery integration:** implemented as a pluggable interface
  (`apps/orders/delivery.py`: `DeliveryProvider` ABC +
  `MockDeliveryProvider`), not a real G4S API integration — no G4S
  credentials exist, and the concept doc says "hooks for," not "fully
  integrate." The mock provider generates a realistic tracking number and
  simulated status, in the same shape a real `G4SDeliveryProvider` would
  return, so swapping providers later is a drop-in change guarded by a
  `DELIVERY_PROVIDER` setting.
- **Receipts:** an HTML receipt page (printable to PDF via the browser),
  not a server-generated PDF file. Adding a PDF library (WeasyPrint needs
  system-level Cairo/Pango dependencies; reportlab is lighter but still a
  new dependency) is more than this pass needs — HTML satisfies
  "automated receipt generation per purchase" without a heavy new
  dependency. Noted as a follow-up if a downloadable PDF is later
  required.
- **Transaction fee on cancellation:** a flat 5% of the order total,
  since the concept doc says "with transaction fee deduction" but doesn't
  specify a rate. Defined as a named constant
  (`CANCELLATION_FEE_PERCENT`), easy to change or make configurable
  later.
- **Delivery fee:** a flat fee per order (constant, not computed from
  weight/distance — no shipping-rate data exists), added to the
  product subtotal for the order total.
- **Non-sequential IDs:** `Order` gets a UUID primary key, same rationale
  as `Product` (orders carry PII — names, addresses — so sequential
  auto-IDs would let anyone enumerate `/orders/1`, `/orders/2`, etc.). A
  separate short, human-friendly `order_number` (e.g. `ORD-7F3K9Q2A`) is
  what's shown to customers on receipts/tracking, since raw UUIDs are
  unfriendly to read aloud or type.
- **Order line items snapshot price and name at purchase time**
  (`OrderItem.product_name`, `unit_price`) rather than only FK-ing to the
  live `Product` — standard e-commerce practice, so a later price change
  or product deletion doesn't retroactively alter historical orders.
  `OrderItem.product` stays as a nullable `SET_NULL` FK for convenience
  (e.g. linking back to the current product page) without being load-bearing.
- **Dashboard integration:** the sidebar's disabled "Orders" placeholder
  (added in the dashboard sub-project) becomes a real link to a staff-only
  order list + detail view (view details, update status, see the
  receipt) — this is the natural point where the dashboard shell gets its
  second real feature, mirroring how branding became its first.
- **Cancellable states:** only `pending` and `processing` orders can be
  cancelled by the customer (via the tracking page) or staff (via the
  dashboard) — once `shipped`, cancellation isn't offered (a real return
  process is out of scope here, not in the concept doc).

## Design

**Files:**
- `apps/orders/models.py` (modify) — `Cart` (nullable `user` FK,
  `session_key`), `CartItem` (`cart` FK, `product` FK, `quantity`,
  unique together), `Order` (UUID pk, `order_number` unique, nullable
  `user` FK, `customer_name/email/phone`, `shipping_address`, `status`
  choices, `delivery_provider`, `tracking_number`, `subtotal`,
  `delivery_fee`, `total`, `transaction_fee`, `refund_amount` nullable,
  `created_at`, `updated_at`, `cancelled_at` nullable), `OrderItem`
  (`order` FK, nullable `product` FK, `product_name`, `unit_price`,
  `quantity`, `line_total`).
- `apps/orders/delivery.py` (new) — `DeliveryProvider` ABC,
  `MockDeliveryProvider`, `get_delivery_provider()` factory.
- `apps/orders/cart.py` (new) — `get_or_create_cart(request)` helper
  (session-key based for anonymous, `user`-based when authenticated).
- `apps/orders/views.py` (new) — `cart_detail`, `add_to_cart`,
  `remove_from_cart`, `update_cart_item`, `checkout` (GET form / POST
  creates `Order` + `OrderItem`s from cart, calls the delivery provider,
  clears cart), `order_confirmation` (receipt), `order_tracking`
  (order_number + email lookup form), `order_cancel` (POST, only if
  cancellable, computes refund).
- `apps/orders/forms.py` (new) — `CheckoutForm`, `OrderTrackingForm`.
- `apps/orders/urls.py` (new) — `cart/`, `cart/add/<uuid:product_id>/`,
  `cart/remove/<int:item_id>/`, `checkout/`,
  `orders/<str:order_number>/`, `orders/track/`,
  `orders/<str:order_number>/cancel/`.
- `config/urls.py` (modify) — mount `apps.orders.urls` under `orders/`.
- `apps/orders/admin.py` (modify) — register all four models (readonly
  where snapshot data shouldn't be hand-edited).
- `apps/dashboard/views.py` (modify) — `OrderListView`,
  `OrderDetailView` (staff-only, status update form).
- `apps/dashboard/urls.py` (modify) — `orders/`, `orders/<uuid:pk>/`.
- `templates/dashboard/base_dashboard.html` (modify) — enable the
  "Orders" sidebar link.
- `templates/orders/cart.html`, `checkout.html`, `receipt.html`,
  `tracking.html` (new).
- `templates/dashboard/order_list.html`, `order_detail.html` (new).
- `templates/products/product_detail.html` (modify) — the disabled "Add
  to Cart" button becomes a real form POST to `orders:add_to_cart`.
- `templates/base.html` (modify) — cart icon badge count reads from the
  real cart instead of the hardcoded `0`.
- Tests: `apps/orders/tests/test_models.py`, `test_cart.py`,
  `test_delivery.py`, `test_views.py`; `apps/dashboard/tests/test_views.py`
  (modify, add order list/detail cases).

**Data flow:** `get_or_create_cart(request)` is the single entry point
every cart-touching view uses, so anonymous-vs-authenticated resolution
lives in one place. `checkout()` is the only place that converts a
`Cart`/`CartItem`s into an `Order`/`OrderItem`s — it snapshots product
name/price, computes subtotal/delivery_fee/total, calls
`get_delivery_provider().create_shipment(order)` for a tracking number,
and deletes the cart. `order_cancel()` is the only place that computes
`transaction_fee`/`refund_amount` and transitions `status`.

**Testing:** `@pytest.mark.django_db` throughout. Cart tests cover
session-based anonymous carts (using Django's test `Client`, which
persists cookies/session across requests) and quantity edge cases
(adding an already-in-cart product increments quantity rather than
duplicating the row, per the `unique_together` constraint). Checkout
tests verify the snapshot behavior (change the product's price after
checkout, confirm the existing order's `OrderItem.unit_price` is
unaffected). Cancellation tests verify the fee math and that shipped
orders can't be cancelled. Delivery tests exercise `MockDeliveryProvider`
directly (no network calls, this is a hook, not a live integration).

**Error handling:** `checkout()` rejects an empty cart (redirects back to
the cart page with a message, doesn't create a zero-item order).
`order_cancel()` and the dashboard status-update form reject invalid
state transitions (e.g. cancelling an already-cancelled or shipped
order) with a Django message rather than a raw exception.
