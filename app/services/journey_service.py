"""Local visitor journey context; the existing pass remains the bearer credential."""
from flask import session
from app import db
from app.models import Festival, AtharPass, RecoveryTransfer, DemandRequest


def journey_source(explicit=None):
    for candidate in (explicit, session.get("visitor_source_id")):
        if candidate is not None:
            festival = db.session.get(Festival, candidate)
            if festival and festival.is_demo:
                return festival
    return None


def remember_source(festival_id):
    festival = journey_source(festival_id)
    if festival:
        session["visitor_source_id"] = festival.id
    return festival


def resolve_pass(athar_pass, backwards=False):
    """Follow a transfer chain safely, retaining one card per original journey."""
    seen = set()
    while athar_pass and athar_pass.demand_request_id not in seen:
        demand_id = athar_pass.demand_request_id
        seen.add(demand_id)
        if backwards:
            transfer = RecoveryTransfer.query.filter_by(replacement_demand_id=demand_id).first()
            next_id = transfer.original_demand_id if transfer else None
        else:
            transfer = RecoveryTransfer.query.filter_by(original_demand_id=demand_id).first()
            next_id = transfer.replacement_demand_id if transfer else None
        if next_id is None:
            return athar_pass
        demand = db.session.get(DemandRequest, next_id)
        if not demand or not demand.athar_pass:
            return None
        athar_pass = demand.athar_pass
    return None


def remember_pass(athar_pass):
    root = resolve_pass(athar_pass, backwards=True)
    if not root:
        return
    from app.services.account_service import account_mode
    if account_mode():
        if not journey_source():
            remember_source(root.demand_request.source_festival_id)
        return
    tokens = session.get("visitor_passes", [])
    tokens = [token for token in tokens if token != root.pass_token]
    session["visitor_passes"] = (tokens + [root.pass_token])[-12:]
    if not journey_source():
        remember_source(root.demand_request.source_festival_id)


def current_passes():
    result, seen = [], set()
    from app.services.account_service import account_mode, visitor_id
    from app.models import VisitorJourneyOwnership
    if account_mode():
        account_id = visitor_id()
        if account_id is None:
            return []
        roots = (AtharPass.query.join(VisitorJourneyOwnership,
                 AtharPass.demand_request_id == VisitorJourneyOwnership.root_demand_id)
                 .filter(VisitorJourneyOwnership.account_id == account_id)
                 .order_by(AtharPass.id.desc()).all())
    else:
        roots = [AtharPass.query.filter_by(pass_token=token).first()
                 for token in reversed(session.get("visitor_passes", []))]
    for root in roots:
        active = resolve_pass(root) if root else None
        if active and active.id not in seen:
            result.append(active)
            seen.add(active.id)
    return result
