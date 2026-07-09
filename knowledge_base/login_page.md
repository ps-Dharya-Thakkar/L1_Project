# Test Design Reference: Login Page

## Feature Overview
A standard login page with fields: Email/Username, Password, "Remember Me" checkbox,
"Forgot Password?" link, and a "Login" submit button. Backed by an authentication
API that returns success (redirect to dashboard) or failure (inline error message).

## Applicable Test Categories

### 1. Functional / Positive
- Valid username + valid password logs the user in and redirects to the dashboard.
- "Remember Me" checked persists the session across browser restarts.
- "Remember Me" unchecked ends the session when the browser closes.
- Password field masks input by default; a "show password" toggle (if present)
  reveals plain text.
- Pressing Enter/Return in the password field submits the form same as clicking Login.
- Login succeeds regardless of leading/trailing whitespace trimming rules defined
  by the product (verify whichever rule is implemented).

### 2. Negative / Error Handling
- Invalid password with a valid username shows a generic error (does not reveal
  whether the username exists — avoid username enumeration).
- Non-existent username shows the same generic error as invalid password.
- Empty username field blocks submission with a "required" inline message.
- Empty password field blocks submission with a "required" inline message.
- Both fields empty shows both required messages simultaneously.
- Account locked after N failed attempts shows a lockout message with guidance
  (e.g., "try again in 15 minutes" or "reset your password").
- Expired or revoked session token, if pre-filled/auto-login attempted, falls
  back to the login form instead of erroring silently.

### 3. Boundary / Input Validation
- Username/email field at max allowed character length is accepted.
- Username/email field one character over max length is rejected or truncated
  per spec.
- Password field at minimum allowed length succeeds; one character under
  minimum is rejected with a clear message.
- SQL-injection-style strings (e.g., `' OR '1'='1`) in either field are safely
  rejected/escaped, not executed against the backend.
- Script/HTML tags in input fields are sanitized and not reflected/executed
  (XSS check) in the error message or page.
- Unicode/emoji characters in the username field behave per spec (accepted or
  rejected consistently, not causing a crash).

### 4. UI / UX
- Field labels, placeholder text, and button text render correctly at
  standard and small (mobile) viewport widths.
- Tab order moves logically: Username → Password → Remember Me → Login → Forgot Password.
- Error messages are visually distinct (e.g., red text/icon) and announced to
  screen readers (aria-live region).
- Login button is disabled (or shows a loading spinner) while the request is
  in flight, preventing double submission.
- Autofill from the browser/password manager populates fields correctly.
- Focus automatically moves to the first invalid field after a failed
  validation attempt.

### 5. Security
- Password is never transmitted or logged in plaintext (verify request is over HTTPS).
- Password field has `autocomplete="current-password"` and type="password".
- No sensitive data (password, tokens) appears in browser console or network
  logs beyond the encrypted request body.
- CSRF protection token is present and validated on the login POST request.
- Rate limiting / CAPTCHA appears after repeated failed attempts to deter
  brute-force attacks.
- Session cookie is marked `HttpOnly` and `Secure`.

### 6. Accessibility
- All fields have associated `<label>` elements (not placeholder-only labels).
- Page is fully operable via keyboard alone (no mouse required).
- Color contrast of text and error states meets WCAG AA (4.5:1 for normal text).
- Screen reader announces field purpose, required state, and validation errors.

### 7. Compatibility
- Login flow works consistently across Chrome, Firefox, Safari, and Edge
  (latest two versions).
- Login flow works on iOS Safari and Android Chrome mobile browsers.
- Page renders correctly with browser zoom at 200%.

## Suggested Priority Mapping
- High: valid login, invalid credentials, empty field validation, lockout, HTTPS/session security.
- Medium: boundary lengths, autofill, tab order, cross-browser.
- Low: emoji/unicode edge inputs, 200% zoom rendering.
