# Account-based MVP

## Setup

1. Back up the SQLite database; the app creates three additive tables without replacing existing data.
2. Use the existing virtual environment and requirements. No new packages are required.
3. Ensure ATHAR_LEGACY_DEMO is unset. Create an administrator via
   `python -m flask --app app:create_app create-admin` and enter a unique test password interactively.
4. Run `python -m flask --app app:create_app run` on the local machine.
5. At /register/visitor, create a fictional visitor account. At /register/business, apply for an
   existing test provider. In a separate private browser window sign in at /login/admin and approve
   the business account after verifying the applicant. Only one approved account per demo provider
   is permitted by the pilot review workflow.
6. Sign in as the approved business in its own browser session. In the visitor browser request an
   experience, then approve or decline as the relevant provider.
7. Sign out and sign in from another browser to verify the visitor's own journey history.
8. Run `python -m pytest -q`. Older regression fixtures explicitly use legacy mode, while
   test_accounts.py exercises the default authenticated mode.

## Boundaries

- Password hashes (Werkzeug), revocable server-side sessions, CSRF, role and ownership checks,
  time-limited sign-in sessions, and a five-attempt temporary account lockout.
- Visitor ownership is saved atomically with each new demand and resolved through recovery chains.
  Anonymous reservations made before this upgrade cannot be automatically claimed. Existing demo
  data remains available to authorized operators; record new visitor requests for the final demo.
- Business management is scoped to the approved provider. Regional aggregate impact remains public;
  individual economic journey records and the full AI report require administrator access.
  Businesses can view their own action board plus aggregate discovery signals.
- Business signup is an application, not independently verified ownership. Approval must be performed
  by a trusted administrator. Account email identifiers are not verified.
- Local pilot only: no MFA, password reset, email verification, distributed rate limit, or full
  production security assessment. Use fictional identities, unique test passwords, and HTTPS
  before remote deployment. Set ATHAR_HTTPS=1 only behind HTTPS, and configure a strong persistent
  SECRET_KEY outside Git for deployment. Do not commit databases or credentials.
- The old recording flow can be run against an isolated database with ATHAR_LEGACY_DEMO=1 and existing
  demo passwords. Legacy mode is blocked outside loopback and must stay disabled for the new MVP.
- Digital passport, announcements and notifications can now use authenticated account IDs; they are
  subsequent features, not part of this patch.
