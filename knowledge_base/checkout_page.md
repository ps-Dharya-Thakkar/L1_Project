# Test Design Reference: Checkout Page

## Feature Overview
E-commerce checkout with cart summary, shipping address form, payment method
selection (card / UPI / wallet), promo code field, and a "Place Order" button.

## Applicable Test Categories

### 1. Functional / Positive
- Valid shipping address, valid payment method, and available stock results
  in a successful order confirmation with an order ID.
- Applying a valid, active promo code correctly reduces the total and
  reflects it in the order summary.
- Selecting each supported payment method (card, UPI, wallet, COD) completes
  the order end-to-end for that method.
- Order confirmation email/SMS is sent after successful payment.

### 2. Negative / Error Handling
- Expired or invalid promo code shows an inline error and does not change the total.
- Payment failure (declined card) shows a clear error and keeps the cart intact
  (does not clear items).
- Out-of-stock item detected at checkout blocks order placement with a
  specific message identifying the item.
- Invalid/incomplete shipping address (missing required field, invalid postal
  code) blocks submission with field-level errors.

### 3. Boundary / Input Validation
- Cart with the maximum allowed number of line items processes correctly.
- Cart with a single item and minimum order value (if a minimum exists) is
  handled per policy (accepted or blocked with a message).
- Quantity field respects min (1) and max (stock-limited) boundaries; entering
  0 or a negative number is rejected.
- Promo code field respects max length and rejects clearly invalid formats
  (e.g., SQL-injection strings) without server errors.

### 4. UI / UX
- Order summary (subtotal, tax, shipping, discount, total) recalculates live
  as promo codes or quantities change, without requiring a page reload.
- "Place Order" button is disabled while payment is processing, and shows a
  loading indicator to prevent duplicate charges.
- Saved addresses/payment methods (if supported) pre-fill correctly and can
  be edited without breaking checkout state.

### 5. Security
- Payment page/iframe is served over HTTPS; card data is not directly
  handled by the app's own servers unless PCI-DSS compliant (tokenization
  expected).
- Card number, CVV are masked in the UI and not present in browser storage
  or logs.
- Idempotency key or equivalent prevents duplicate order creation on
  double-click or network retry.

### 6. Compatibility
- Checkout completes successfully across major browsers and on mobile web,
  including with slow/unstable network conditions (retry logic verified).

## Suggested Priority Mapping
- High: successful order for each payment method, payment failure handling,
  out-of-stock blocking, double-submission prevention.
- Medium: promo code edge cases, live summary recalculation.
- Low: max line item stress cases, saved address edit flows.
