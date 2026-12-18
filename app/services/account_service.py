"""Database-backed demo accounts, revocable sessions and root journey ownership."""
import hashlib
import re
import secrets
import time

from flask import abort, current_app, session
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash
from app import db
from app.models import UserAccount, AccountSession, VisitorJourneyOwnership, Business

SESSION_SECONDS = 8 * 60 * 60


class AccountError(ValueError):
    pass


def account_mode():
    # The only bypass is an explicitly enabled, loopback-only legacy demo.
    return not current_app.config.get("ATHAR_LEGACY_DEMO", False)


def normalized_email(value):
    return value.strip().casefold()


def create_account(email, name, password, role, business_id=None):
    email, name = normalized_email(email), name.strip()
    if len(email) > 254 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        raise AccountError("Enter a valid email address.")
    if not 1 <= len(name) <= 100:
        raise AccountError("Enter your name (up to 100 characters).")
    if not 8 <= len(password) <= 128:
        raise AccountError("Choose a password of 12–128 characters.")
    if role not in ("visitor", "business", "admin"):
        raise AccountError("Invalid account type.")
    if role == "business":
        business = db.session.get(Business, business_id) if business_id else None
        if not business or not business.is_demo:
            raise AccountError("Choose an existing demonstration business.")
    elif business_id is not None:
        raise AccountError("Invalid business assignment.")
    account = UserAccount(email=email, display_name=name, password_hash=generate_password_hash(password),
                          role=role, business_id=business_id,
                          status="pending" if role == "business" else "active")
    db.session.add(account)
    try:
        db.session.commit()
    except IntegrityError as exc:
        db.session.rollback()
        raise AccountError("Unable to create account. Try signing in or use another email.") from exc
    return account


def session_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def current_account():
    if not account_mode():
        return None
    token = session.get("athar_auth")
    if not isinstance(token, str):
        return None
    record = db.session.get(AccountSession, session_hash(token))
    if not record or record.expires_at <= int(time.time()):
        return None
    account = db.session.get(UserAccount, record.account_id)
    return account if account and account.status == "active" else None


def end_session():
    token = session.get("athar_auth")
    if isinstance(token, str):
        record = db.session.get(AccountSession, session_hash(token))
        if record:
            db.session.delete(record)
            db.session.commit()
    session.clear()


def sign_in(email, password, role):
    account = UserAccount.query.filter_by(email=normalized_email(email)).first()
    now = int(time.time())
    if not account or account.locked_until > now or len(password) > 128:
        raise AccountError("Invalid credentials or temporarily locked account.")
    if not check_password_hash(account.password_hash, password):
        account.failed_attempts += 1
        if account.failed_attempts >= 5:
            account.locked_until = now + 300
            account.failed_attempts = 0
        db.session.commit()
        raise AccountError("Invalid credentials or temporarily locked account.")
    if account.role != role:
        raise AccountError("Sign in through the correct account portal.")
    if account.status != "active":
        raise AccountError("This account is awaiting approval or is disabled.")
    end_session()
    account.failed_attempts = 0
    account.locked_until = 0
    # An unpredictable server-side session can be revoked even if a cookie is copied.
    token = secrets.token_urlsafe(32)
    AccountSession.query.filter(AccountSession.expires_at <= now).delete(synchronize_session=False)
    db.session.add(AccountSession(token_hash=session_hash(token), account_id=account.id,
                                 expires_at=now + SESSION_SECONDS))
    db.session.commit()
    session["athar_auth"] = token
    session.permanent = True
    return account


def visitor_id():
    account = current_account()
    return account.id if account and account.role == "visitor" else None


def owns_pass(athar_pass):
    if not account_mode():
        return True
    from app.services.journey_service import resolve_pass
    root = resolve_pass(athar_pass, backwards=True)
    owner = db.session.get(VisitorJourneyOwnership, root.demand_request_id) if root else None
    return owner is not None and owner.account_id == visitor_id()


def require_owned_pass(athar_pass):
    if not owns_pass(athar_pass):
        abort(404)
