# General Test Design Heuristics (Applies Across Features)

## CRUD/UI Heuristic Categories
When no feature-specific reference exists, fall back to these universal
categories to design test cases for any UI screen:

1. **Functional/Positive** – The feature does what it's supposed to do with
   valid, expected input.
2. **Negative** – The feature is given invalid input or invoked in an invalid
   state, and fails gracefully with a clear message.
3. **Boundary Value Analysis** – Test at the edges: min, min-1, max, max+1,
   zero, empty, and just-over-limit values for every input field.
4. **Equivalence Partitioning** – Group inputs into valid/invalid classes and
   test one representative from each class rather than every possible value.
5. **UI/UX** – Layout, responsiveness, tab order, loading states, disabled
   states, and visual feedback.
6. **Security** – Injection attacks (SQLi, XSS), authentication/authorization
   checks, data exposure in transit/logs, CSRF, rate limiting.
7. **Accessibility (a11y)** – Keyboard navigation, screen reader labels,
   color contrast (WCAG AA), focus management.
8. **Compatibility** – Cross-browser, cross-device, cross-OS, different
   network conditions.
9. **Performance (smoke-level)** – Basic response-time sanity check under
   normal load (full load testing is usually a separate test type).
10. **Error Recovery / Resilience** – Network drop mid-action, server 5xx
    response, session timeout mid-flow.

## CIRCLE / FEW HICCUPS Style Mnemonics (for reference)
- **CIRCLE**: Comparable products, Interfaces, Requirements, Configuration,
  Limitations, Extremities/edge cases.
- **FEW HICCUPS**: Familiar problems, Explore, Wander, History, Image,
  Comparable products, Claims, User expectations, Product/Product limits,
  Standards/Statutes.

## Writing a Good Test Case
A test case should include: ID, Title, Preconditions, Test Steps, Test Data,
Expected Result, Priority (High/Medium/Low), and Type (Functional/Negative/
Boundary/UI/Security/Accessibility/Compatibility).

## Priority Guidance
- **High**: Core happy path, data integrity, security-critical flows, anything
  that blocks the primary user journey if broken.
- **Medium**: Secondary flows, non-critical validation, most UI/UX checks.
- **Low**: Rare edge cases, cosmetic issues, unlikely input combinations.
