# Test Design Reference: Forgot / Reset Password Flow

## Feature Overview
"Forgot Password?" link on the login page leads to an email-entry form, which
sends a reset link/OTP. The reset link leads to a new-password form.

## Applicable Test Categories

### 1. Functional / Positive
- Entering a registered email sends a reset link/OTP and shows a confirmation
  message.
- Clicking a valid reset link within its validity window allows setting a new
  password and logging in with it.
- Old password no longer works immediately after a successful reset.

### 2. Negative / Error Handling
- Entering an unregistered email shows the same generic confirmation message
  as a registered one (avoid account enumeration via response differences).
- Using an expired reset link shows a clear "link expired" message with an
  option to request a new one.
- Reusing an already-used reset link is rejected.
- New password that violates policy (too short, matches old password if
  disallowed) is rejected with a clear message.

### 3. Boundary / Input Validation
- OTP field accepts only the expected length/format and rejects
  malformed input immediately.
- Reset link token is validated server-side even if the URL is manually
  edited/guessed (no sequential/guessable tokens).

### 4. Security
- Reset tokens are single-use, cryptographically random, and expire within a
  short, defined window (e.g., 15–30 minutes).
- Rate limiting applies to repeated "forgot password" requests for the same
  email/IP to prevent abuse.
- All reset-related requests occur over HTTPS.

### 5. UI / UX
- Clear guidance is shown at each step (email sent, check inbox, link
  expired, success).
- Password strength requirements are visible on the new-password form,
  consistent with the signup form's policy.

## Suggested Priority Mapping
- High: valid reset flow, expired link handling, token single-use enforcement.
- Medium: rate limiting, unregistered email messaging parity.
- Low: OTP format edge cases.
