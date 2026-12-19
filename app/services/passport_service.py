"""Account-scoped, evidence-based digital community passport."""
from datetime import timezone, timedelta
from sqlalchemy.exc import IntegrityError
from app import db
from app.models import (Community, CommunityPassportStamp, DiscoveryInterest,
                        VisitorJourneyOwnership, DemandRequest, UserAccount, VerifiedCommunityStamp, ReverseTourismInterest)
from app.services.impact_service import get_regional_impact

PILOT_COMMUNITIES = ("Liwa", "Madinat Zayed", "Al Sila", "Dalma Island", "Al Mirfa", "Ghayathi")
UAE = timezone(timedelta(hours=4))

# The seal symbols communicate different community attributes, not official emblems.
SYMBOLS = {"Liwa": "☀", "Madinat Zayed": "❖", "Al Sila": "≋",
           "Dalma Island": "◈", "Al Mirfa": "≈", "Ghayathi": "✧"}


def _visitor(account_id):
    account = db.session.get(UserAccount, account_id) if account_id else None
    if not account or account.role != "visitor" or account.status != "active":
        raise ValueError("An active visitor account is required.")
    return account


def stamp_community(account_id, community_id):
    _visitor(account_id)
    community = db.session.get(Community, community_id)
    if not community or community.name not in PILOT_COMMUNITIES:
        raise ValueError("Choose a community in the pilot passport.")
    key = (account_id, community_id)
    if db.session.get(CommunityPassportStamp, key):
        return False
    db.session.add(CommunityPassportStamp(account_id=account_id, community_id=community_id))
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        # Duplicate submissions from separate tabs must be idempotent.
        if db.session.get(CommunityPassportStamp, key):
            return False
        raise
    return True


def _utc(value):
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def _uae_date(value):
    if not value:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(UAE).strftime("%d %b %Y")


def passport_data(account_id, impact=None):
    account = _visitor(account_id)
    catalog = {item.name: item for item in Community.query.filter(Community.name.in_(PILOT_COMMUNITIES)).all()}
    declared = {stamp.community_id: stamp for stamp in CommunityPassportStamp.query.filter_by(account_id=account_id)}
    attested = {stamp.community_id: stamp for stamp in VerifiedCommunityStamp.query.filter_by(account_id=account_id)}
    root_ids = {row.root_demand_id for row in VisitorJourneyOwnership.query.filter_by(account_id=account_id)}
    # Use the existing validated impact engine, never client-provided completion flags.
    impact = impact if impact is not None else get_regional_impact() if root_ids else {"journeys": []}
    valid_journeys = [j for j in impact["journeys"] if j["original_id"] in root_ids]
    completed_ids = [j["current_id"] for j in valid_journeys if j["status"] == "redeemed"]
    completed = DemandRequest.query.filter(DemandRequest.id.in_(completed_ids)).all() if completed_ids else []
    completion_stamps = {}
    for demand in completed:
        provider = demand.offer.business
        if not (demand.offer.is_demo and provider.is_demo):
            continue
        when = demand.athar_pass.transaction.completed_at
        previous = completion_stamps.get(provider.community_id)
        # SQLite returns naive UTC; compare compatible timestamps.
        normalized = when if when.tzinfo else when.replace(tzinfo=timezone.utc)
        if previous is None or normalized < previous:
            completion_stamps[provider.community_id] = normalized
    completed = [d for d in completed if d.offer.is_demo and d.offer.business.is_demo]
    completed_ids = {d.id for d in completed}
    recovered = sum(1 for j in valid_journeys if j["current_id"] in completed_ids and j["recovered"])
    dated = sum(1 for d in completed if d.itinerary is not None)
    interests = DiscoveryInterest.query.filter_by(visitor_key=f"account:{account_id:032x}",
                                                   consent_given=True, is_demo=True).count()

    communities = []
    for name in PILOT_COMMUNITIES:
        item = catalog.get(name)
        manual = declared.get(item.id) if item else None
        actual = completion_stamps.get(item.id) if item else None
        checkin = attested.get(item.id) if item else None
        verified_dates = [value for value in (actual, _utc(checkin.verified_at) if checkin else None) if value]
        verified_at = min(verified_dates) if verified_dates else None
        stamped = verified_at is not None
        communities.append(dict(name=name, symbol=SYMBOLS[name], id=item.id if item else None,
                                description=item.description if item else None,
                                stamped=stamped, explored=manual is not None or stamped,
                                completed=actual is not None, checkin=checkin is not None,
                                declared=manual is not None, verified_at=verified_at,
                                date=_uae_date(verified_at),
                                exploration_date=_uae_date(manual.stamped_at) if manual else None))
    count = sum(c["stamped"] for c in communities)
    explored_count = sum(c["explored"] for c in communities)
    total = len(PILOT_COMMUNITIES)
    tier = "Golden" if count == total else "Silver" if count >= 3 else "Bronze" if count >= 1 else "Explorer"
    golden_since = max(c["verified_at"] for c in communities) if count == total else None
    # Post-Golden missions create reasons to return, not merely collect every badge at once.
    missions = []
    if golden_since:
        later_completion = any(_utc(d.athar_pass.transaction.completed_at) > golden_since for d in completed)
        later_discovery = any(_utc(item.created_at) > golden_since for item in DiscoveryInterest.query.filter_by(
            visitor_key=f"account:{account_id:032x}", consent_given=True, is_demo=True))
        later_reverse = any(_utc(item.created_at) > golden_since for item in ReverseTourismInterest.query.filter_by(
            visitor_key=f"account:{account_id:032x}", consent_given=True, is_demo=True))
        missions = [
            dict(title="Local Legacy", description="Complete another local experience after earning Golden status.",
                 done=later_completion, endpoint="main.festivals", action="Find an experience"),
            dict(title="Create the Next Experience", description="Record a new unmet experience interest after earning Golden status.",
                 done=later_discovery, endpoint="main.discover", action="Share an idea"),
            dict(title="Beyond the Festival", description="Register new off-season buying interest after earning Golden status.",
                 done=later_reverse, endpoint="main.reverse_tourism", action="Stay connected"),
        ]
    # These are personal demo accomplishments, not official certifications or financial rewards.
    achievements = [
        ("first", "First Step", "Begin an account-linked journey or collect your first stamp.", "↗", explored_count > 0 or bool(valid_journeys)),
        ("explorer", "Community Explorer", "Record exploration of three different communities.", "◎", explored_count >= 3),
        ("local", "Local Champion", "Complete an experience with a local provider.", "♥", bool(completed)),
        ("recovery", "Second Chance Hero", "Complete an experience after a successful recovery transfer.", "↻", recovered > 0),
        ("journey", "Journey Master", "Complete a reserved experience with a dated itinerary.", "▦", dated > 0),
        ("opportunity", "Opportunity Creator", "Register an unmet customer interest through Athar Discover.", "✧", interests > 0),
        ("ambassador", "Al Dhafra Ambassador", "Earn all six verified community stamps.", "★", count == total),
    ]
    return dict(holder=account.display_name, communities=communities, count=count, total=total,
                explored_count=explored_count, golden_since=_uae_date(golden_since), missions=missions,
                missions_done=sum(m["done"] for m in missions),
                tier=tier, progress=round(100*count/total), achievements=[
                    dict(key=key, title=title, description=description, icon=icon, unlocked=unlocked)
                    for key, title, description, icon, unlocked in achievements],
                unlocked_count=sum(a[4] for a in achievements), completed_count=len(completed),
                recovered_count=recovered, dated_count=dated, interest_count=interests)
