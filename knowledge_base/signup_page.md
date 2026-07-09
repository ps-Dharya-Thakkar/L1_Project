# Test Design Reference: Signup / Registration Page

## Feature Overview
Registration form with fields: Full Name, Email, Password, Confirm Password,
Terms & Conditions checkbox, and a "Create Account" button. May include email
verification as a follow-up step.

## Applicable Test Categories

### 1. Functional / Positive
- Valid inputs in all fields with T&C accepted creates the account and
  triggers a verification email.
- User is redirected to a "check your email" confirmation screen after signup.
- Clicking the verification link activates the account and allows login.
- Resending the verification email works and invalidates the previous link
  (or extends its validity, per spec).

### 2. Negative / Error Handling
- Duplicate email (already registered) shows a clear error without revealing
  whether it's registered under OAuth vs. password (avoid account enumeration
  where relevant).
- Password and Confirm Password mismatch blocks submission with a clear message.
- Unchecked Terms & Conditions checkbox blocks submission.
- Invalid email format (missing @, missing domain) is rejected client-side
  before hitting the server.
- Weak password (below policy: length, character classes) is rejected with
  guidance on requirements.

### 3. Boundary / Input Validation
- Name field accepts min/max length names including hyphenated and
  apostrophe'd names (e.g., "Anne-Marie O'Brien").
- Password at exactly the minimum/maximum allowed length is handled correctly.
- Email at maximum allowed length (per RFC 5321, 254 chars) is accepted.
- Special characters and internationalized domain names in email are handled
  per the product's supported locale list.

### 4. UI / UX
- Password strength meter updates in real time as the user types.
- Inline validation (green check / red X) appears next to each field as the
  user tabs out, without waiting for full form submission.
- Confirm Password field masks input in sync with the Password field's
  show/hide toggle.

### 5. Security
- Passwords are hashed (never stored/transmitted in plaintext); verify over HTTPS.
- Email verification links expire after a defined window (e.g., 24 hours).
- Signup endpoint is rate-limited to prevent bot/spam account creation.
- CAPTCHA or equivalent bot-detection triggers after suspicious activity.

### 6. Accessibility
- Password requirements are announced to screen readers, not shown only as
  a visual tooltip.
- Form errors are grouped and summarized at the top of the form for screen
  reader users, in addition to inline messages.

## Suggested Priority Mapping
- High: successful signup, duplicate email, password mismatch, weak password rejection.
- Medium: verification link expiry, resend flow, strength meter.
- Low: internationalized email edge cases.
