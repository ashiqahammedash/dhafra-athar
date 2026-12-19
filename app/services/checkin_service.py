"""One-time staff-attested community check-ins for the local demonstration."""
import hashlib
import re
import secrets
import time
from datetime import datetime, timezone
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from app import db
from app.models import Community, UserAccount, CommunityCheckInChallenge, VerifiedCommunityStamp
from app.services.passport_service import PILOT_COMMUNITIES, passport_data

CHECKIN_SECONDS = 300


class CheckInError(ValueError):
    pass


def _hash(token):
    return hashlib.sha256(token.encode("ascii")).hexdigest()


def _pilot_community(community_id):
    community = db.session.get(Community, community_id) if community_id else None
    if not community or community.name not in PILOT_COMMUNITIES:
        raise CheckInError("Choose a configured pilot community.")
    return community


def _is_verified(account_id, community_id):
    return any(c["id"] == community_id and c["stamped"] for c in passport_data(account_id)["communities"])


def issue_checkin(account_id, community_id):
    account = db.session.get(UserAccount, account_id) if account_id else None
    if not account or account.status != "active" or account.role != "visitor":
        raise CheckInError("Active visitor access required.")
    community = _pilot_community(community_id)
    if _is_verified(account.id, community.id):
        raise CheckInError("This community is already verified in your passport.")
    now = int(time.time())
    token = secrets.token_urlsafe(24)
    # A fresh code invalidates earlier unused codes for this visitor and community.
    db.session.execute(update(CommunityCheckInChallenge).where(
        CommunityCheckInChallenge.account_id == account.id,
        CommunityCheckInChallenge.community_id == community.id,
        CommunityCheckInChallenge.consumed_at.is_(None),
        CommunityCheckInChallenge.revoked_at.is_(None),
    ).values(revoked_at=now))
    challenge = CommunityCheckInChallenge(token_hash=_hash(token), account_id=account.id,
                 community_id=community.id, issued_at=now, expires_at=now + CHECKIN_SECONDS)
    db.session.add(challenge)
    db.session.commit()
    return token, challenge


def validate_checkin(validator_id, community_id, token):
    validator = db.session.get(UserAccount, validator_id) if validator_id else None
    if not validator or validator.status != "active" or validator.role not in ("business", "admin"):
        raise CheckInError("Authorized representative access required.")
    community = _pilot_community(community_id)
    if validator.role == "business":
        if not validator.business or not validator.business.is_demo or validator.business.community_id != community.id:
            raise CheckInError("Your business can validate only its assigned community.")
    token = token.strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]{32}", token):
        raise CheckInError("Invalid, expired, already used or replaced check-in code.")
    challenge = CommunityCheckInChallenge.query.filter_by(token_hash=_hash(token)).first()
    now = int(time.time())
    if not challenge or challenge.consumed_at is not None or challenge.revoked_at is not None or challenge.expires_at <= now:
        raise CheckInError("Invalid, expired, already used or replaced check-in code.")
    if challenge.community_id != community.id:
        raise CheckInError("This code belongs to a different community.")
    visitor = db.session.get(UserAccount, challenge.account_id)
    if not visitor or visitor.role != "visitor" or visitor.status != "active":
        raise CheckInError("The visitor account is not eligible.")
    if _is_verified(visitor.id, community.id):
        raise CheckInError("This visitor already has a verified stamp for this community.")
    try:
        # Claim the one-time code and write the audit stamp in one DB transaction.
        result = db.session.execute(update(CommunityCheckInChallenge).where(
            CommunityCheckInChallenge.id == challenge.id,
            CommunityCheckInChallenge.community_id == community.id,
            CommunityCheckInChallenge.consumed_at.is_(None),
            CommunityCheckInChallenge.revoked_at.is_(None),
            CommunityCheckInChallenge.expires_at > int(time.time()),
        ).values(consumed_at=now))
        if result.rowcount != 1:
            db.session.rollback()
            raise CheckInError("Invalid, expired, already used or replaced check-in code.")
        stamp = VerifiedCommunityStamp(account_id=visitor.id, community_id=community.id,
                    challenge_id=challenge.id, validator_account_id=validator.id,
                    validator_business_id=validator.business_id if validator.role == "business" else None,
                    verified_at=datetime.now(timezone.utc))
        db.session.add(stamp)
        db.session.commit()
        return stamp
    except IntegrityError as exc:
        db.session.rollback()
        raise CheckInError("A verified stamp already exists for this visitor and community.") from exc
