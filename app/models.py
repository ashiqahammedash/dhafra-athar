
from datetime import datetime, timezone
from app import db
import secrets


class Community(db.Model):
    __tablename__ = "communities"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    description = db.Column(db.Text)


class Festival(db.Model):
    __tablename__ = "festivals"

    id = db.Column(db.Integer, primary_key=True)
    community_id = db.Column(
        db.Integer,
        db.ForeignKey("communities.id"),
        nullable=False
    )

    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    category = db.Column(db.String(100))
    start_date = db.Column(db.Date)
    end_date = db.Column(db.Date)
    is_demo = db.Column(db.Boolean, default=True)

    community = db.relationship(
        "Community", backref="festivals"
    )


class Business(db.Model):
    __tablename__ = "businesses"

    id = db.Column(db.Integer, primary_key=True)
    community_id = db.Column(
        db.Integer,
        db.ForeignKey("communities.id"),
        nullable=False
    )

    name = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(100))
    description = db.Column(db.Text)
    is_demo = db.Column(db.Boolean, default=True)

    community = db.relationship(
        "Community", backref="businesses"
    )


class Offer(db.Model):
    __tablename__ = "offers"

    id = db.Column(db.Integer, primary_key=True)

    business_id = db.Column(
        db.Integer,
        db.ForeignKey("businesses.id"),
        nullable=False
    )

    festival_id = db.Column(
        db.Integer,
        db.ForeignKey("festivals.id"),
        nullable=False
    )

    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    category = db.Column(db.String(100))
    price_fils = db.Column(db.Integer, nullable=False)
    total_capacity = db.Column(db.Integer, default=20)
    reserved_capacity = db.Column(db.Integer, default=0)
    active = db.Column(db.Boolean, default=True)
    is_demo = db.Column(db.Boolean, default=True)

    business = db.relationship(
        "Business", backref="offers"
    )

    festival = db.relationship(
        "Festival", backref="offers"
    )


class DemandRequest(db.Model):
    __tablename__ = "demand_requests"

    id = db.Column(db.Integer, primary_key=True)

    source_festival_id = db.Column(
        db.Integer,
        db.ForeignKey("festivals.id"),
        nullable=False
    )

    destination_festival_id = db.Column(
        db.Integer,
        db.ForeignKey("festivals.id"),
        nullable=False
    )

    offer_id = db.Column(
        db.Integer,
        db.ForeignKey("offers.id"),
        nullable=False
    )

    quantity = db.Column(db.Integer, nullable=False)
    quoted_price_fils = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(30), default="requested")
    consent_given = db.Column(db.Boolean, default=False)
    is_demo = db.Column(db.Boolean, default=True)

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )

    source_festival = db.relationship(
        "Festival",
        foreign_keys=[source_festival_id]
    )

    destination_festival = db.relationship(
        "Festival",
        foreign_keys=[destination_festival_id]
    )

    offer = db.relationship(
        "Offer", backref="demand_requests"
    )

    @property
    def potential_value_fils(self):
        return self.quantity * self.quoted_price_fils


class AtharPass(db.Model):
    __tablename__ = "athar_passes"

    id = db.Column(db.Integer, primary_key=True)

    demand_request_id = db.Column(
        db.Integer,
        db.ForeignKey("demand_requests.id"),
        nullable=False,
        unique=True
    )

    pass_token = db.Column(
        db.String(100),
        unique=True,
        nullable=False,
        default=lambda: secrets.token_urlsafe(24)
    )

    status = db.Column(db.String(30), default="issued")

    issued_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )

    expires_at = db.Column(db.DateTime(timezone=True))
    redeemed_at = db.Column(db.DateTime(timezone=True))

    demand_request = db.relationship(
        "DemandRequest",
        backref=db.backref("athar_pass", uselist=False)
    )


class Transaction(db.Model):
    __tablename__ = "transactions"

    id = db.Column(db.Integer, primary_key=True)

    pass_id = db.Column(
        db.Integer,
        db.ForeignKey("athar_passes.id"),
        nullable=False,
        unique=True
    )

    amount_fils = db.Column(db.Integer, nullable=False)
    verification_status = db.Column(
        db.String(30), default="pending"
    )

    is_demo = db.Column(db.Boolean, default=True)

    completed_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )

    athar_pass = db.relationship(
        "AtharPass",
        backref=db.backref("transaction", uselist=False)
    )


class RecoveryTransfer(db.Model):

    __tablename__ = "recovery_transfers"

    id = db.Column(db.Integer, primary_key=True)

    original_demand_id = db.Column(
        db.Integer,
        db.ForeignKey("demand_requests.id"),
        nullable=False,
        unique=True
    )

    replacement_demand_id = db.Column(
        db.Integer,
        db.ForeignKey("demand_requests.id"),
        nullable=False,
        unique=True
    )

    original_value_fils = db.Column(
        db.Integer,
        nullable=False
    )

    replacement_value_fils = db.Column(
        db.Integer,
        nullable=False
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )


# ==========================================
# ATHAR DISCOVER
# ==========================================

class DiscoveryInterest(db.Model):

    __tablename__ = "discovery_interests"

    id = db.Column(
        db.Integer, primary_key=True
    )

    source_festival_id = db.Column(
        db.Integer,
        db.ForeignKey("festivals.id"),
        nullable=False
    )

    community_id = db.Column(
        db.Integer,
        db.ForeignKey("communities.id"),
        nullable=False
    )

    experience_key = db.Column(
        db.String(80),
        nullable=False
    )

    quantity = db.Column(
        db.Integer,
        nullable=False
    )

    budget_fils = db.Column(
        db.Integer,
        nullable=False
    )

    visitor_key = db.Column(
        db.String(64),
        nullable=False
    )

    consent_given = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    is_demo = db.Column(
        db.Boolean,
        nullable=False,
        default=True
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        server_default=db.func.now()
    )

    source_festival = db.relationship("Festival")

    community = db.relationship("Community")

    __table_args__ = (

        db.UniqueConstraint(
            "visitor_key",
            "community_id",
            "experience_key",
            name="uq_discovery_visitor_interest"
        ),

        db.CheckConstraint(
            "quantity >= 1 AND quantity <= 10",
            name="ck_discovery_quantity"
        ),

        db.CheckConstraint(
            "budget_fils > 0 AND budget_fils <= 100000",
            name="ck_discovery_budget"
        ),

    )

    @property
    def potential_value_fils(self):

        return self.quantity * self.budget_fils


# ==========================================
# ATHAR REVERSE TOURISM INTELLIGENCE
# ==========================================

class ReverseTourismInterest(db.Model):

    __tablename__ = "reverse_tourism_interests"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    source_festival_id = db.Column(
        db.Integer,
        db.ForeignKey("festivals.id"),
        nullable=False
    )

    home_city = db.Column(
        db.String(80),
        nullable=False,
        index=True
    )

    interest_category = db.Column(
        db.String(80),
        nullable=False,
        index=True
    )

    preferred_frequency = db.Column(
        db.String(30),
        nullable=False
    )

    budget_fils = db.Column(
        db.Integer,
        nullable=False
    )

    visitor_key = db.Column(
        db.String(64),
        nullable=False
    )

    consent_given = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    is_demo = db.Column(
        db.Boolean,
        nullable=False,
        default=True
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    source_festival = db.relationship("Festival")

    __table_args__ = (

        db.UniqueConstraint(
            "visitor_key",
            "home_city",
            "interest_category",
            name="uq_reverse_tourism_interest"
        ),

        db.CheckConstraint(
            "budget_fils > 0 AND budget_fils <= 100000",
            name="ck_reverse_tourism_budget"
        ),

    )


class RequestItinerary(db.Model):
    """Optional schedule attached to a request; existing requests remain unscheduled."""
    __tablename__ = "request_itineraries"

    id = db.Column(db.Integer, primary_key=True)
    demand_request_id = db.Column(db.Integer, db.ForeignKey("demand_requests.id"),
                                  nullable=False, unique=True)
    visit_date = db.Column(db.Date, nullable=False)
    arrival = db.Column(db.Integer, nullable=False)
    leave_origin = db.Column(db.Integer, nullable=False)
    deadline = db.Column(db.Integer, nullable=False)
    session_start = db.Column(db.Integer, nullable=False)
    session_end = db.Column(db.Integer, nullable=False)
    travel_minutes = db.Column(db.Integer, nullable=False)
    buffer_minutes = db.Column(db.Integer, nullable=False)
    demand_request = db.relationship("DemandRequest", backref=db.backref("itinerary", uselist=False))

    @property
    def window(self):
        from app.services.itinerary_service import VisitWindow
        return VisitWindow(self.visit_date, self.arrival, self.leave_origin, self.deadline)

    @property
    def schedule_label(self):
        from app.services.itinerary_service import clock
        return f"{self.visit_date:%d %b %Y} · {clock(self.session_start)}–{clock(self.session_end)} UAE time"

    @property
    def planned_arrival(self):
        from app.services.itinerary_service import clock
        return clock(self.arrival)

    @property
    def planned_departure(self):
        from app.services.itinerary_service import clock
        return clock(self.leave_origin)

    @property
    def latest_finish(self):
        from app.services.itinerary_service import clock
        return clock(self.deadline)


# Accounts are additive tables: no change to existing festival or booking schemas.
class UserAccount(db.Model):
    __tablename__ = "user_accounts"
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(254), nullable=False, unique=True)
    display_name = db.Column(db.String(100), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(16), nullable=False)
    status = db.Column(db.String(16), nullable=False)
    business_id = db.Column(db.Integer, db.ForeignKey("businesses.id"))
    business = db.relationship("Business")
    failed_attempts = db.Column(db.Integer, nullable=False, default=0)
    locked_until = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)


class AccountSession(db.Model):
    __tablename__ = "account_sessions"
    token_hash = db.Column(db.String(64), primary_key=True)
    account_id = db.Column(db.Integer, db.ForeignKey("user_accounts.id"), nullable=False, index=True)
    expires_at = db.Column(db.Integer, nullable=False)


class VisitorJourneyOwnership(db.Model):
    __tablename__ = "visitor_journey_ownership"
    root_demand_id = db.Column(db.Integer, db.ForeignKey("demand_requests.id"), primary_key=True)
    account_id = db.Column(db.Integer, db.ForeignKey("user_accounts.id"), nullable=False, index=True)


class CommunityPassportStamp(db.Model):
    """One self-declared exploration stamp per visitor and community."""
    __tablename__ = "community_passport_stamps"
    account_id = db.Column(db.Integer, db.ForeignKey("user_accounts.id"), primary_key=True)
    community_id = db.Column(db.Integer, db.ForeignKey("communities.id"), primary_key=True)
    stamped_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)


class FestivalAnnouncement(db.Model):
    __tablename__ = "festival_announcements"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(120), nullable=False)
    message = db.Column(db.Text, nullable=False)
    festival_id = db.Column(db.Integer, db.ForeignKey("festivals.id"))
    author_id = db.Column(db.Integer, db.ForeignKey("user_accounts.id"), nullable=False)
    publish_at = db.Column(db.Integer, nullable=False)
    expires_at = db.Column(db.Integer, nullable=False)
    withdrawn = db.Column(db.Boolean, nullable=False, default=False)
    festival = db.relationship("Festival")


class VisitorNotificationRead(db.Model):
    __tablename__ = "visitor_notification_reads"
    account_id = db.Column(db.Integer, db.ForeignKey("user_accounts.id"), primary_key=True)
    notification_key = db.Column(db.String(100), primary_key=True)
    read_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)


class CommunityCheckInChallenge(db.Model):
    """Short-lived, hashed visitor challenge; raw QR data is never stored."""
    __tablename__ = "community_checkin_challenges"
    id = db.Column(db.Integer, primary_key=True)
    token_hash = db.Column(db.String(64), nullable=False, unique=True)
    account_id = db.Column(db.Integer, db.ForeignKey("user_accounts.id"), nullable=False, index=True)
    community_id = db.Column(db.Integer, db.ForeignKey("communities.id"), nullable=False)
    issued_at = db.Column(db.Integer, nullable=False)
    expires_at = db.Column(db.Integer, nullable=False)
    consumed_at = db.Column(db.Integer)
    revoked_at = db.Column(db.Integer)


class VerifiedCommunityStamp(db.Model):
    """Append-only demo staff attestation, one per visitor/community."""
    __tablename__ = "verified_community_stamps"
    account_id = db.Column(db.Integer, db.ForeignKey("user_accounts.id"), primary_key=True)
    community_id = db.Column(db.Integer, db.ForeignKey("communities.id"), primary_key=True)
    challenge_id = db.Column(db.Integer, db.ForeignKey("community_checkin_challenges.id"), nullable=False, unique=True)
    validator_account_id = db.Column(db.Integer, db.ForeignKey("user_accounts.id"), nullable=False)
    validator_business_id = db.Column(db.Integer, db.ForeignKey("businesses.id"))
    verified_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
