"""Account-scoped current-state alerts, a UAE-time journey dashboard and demo announcements."""
from datetime import datetime, timedelta, timezone, time
from flask import request, session
from sqlalchemy.dialects.sqlite import insert
from app import db
from app.models import (DemandRequest, FestivalAnnouncement, Festival, UserAccount,
                        VisitorJourneyOwnership, VisitorNotificationRead)
from app.services.impact_service import get_regional_impact
from app.services.passport_service import passport_data

UAE = timezone(timedelta(hours=4))
STATUS = {
    "requested": ("Reservation requested", "Awaiting the provider's decision.", "Reservation"),
    "unmet": ("Alternative needed", "The original provider cannot fulfill this request. Review available alternatives.", "Recovery"),
    "recovery_proposed": ("Alternative needed", "Review compatible alternatives and choose through your Athar Pass.", "Recovery"),
    "confirmed": ("Reservation confirmed", "Your provider confirmed your reservation.", "Reservation"),
    "redeemed": ("Experience completed", "Your simulated completion is recorded. View your impact receipt.", "Impact"),
}
PASS_STATUS = {"requested": "issued", "unmet": "pending_recovery", "recovery_proposed": "pending_recovery",
               "confirmed": "confirmed", "redeemed": "redeemed"}


def now_uae():
    return datetime.now(UAE)


def uae_label(epoch):
    return datetime.fromtimestamp(epoch, UAE).strftime("%d %b %Y, %H:%M UAE time")


def _parse_local(value):
    # Explicit datetime-local fields are always interpreted in UAE time, never host time.
    parsed = datetime.strptime(value, "%Y-%m-%dT%H:%M")
    return int(parsed.replace(tzinfo=UAE).timestamp())


def publish_announcement(author_id, title, message, festival_id, starts, ends):
    author = db.session.get(UserAccount, author_id)
    if not author or author.role != "admin" or author.status != "active":
        raise ValueError("Administrator access required.")
    title, message = title.strip(), message.strip()
    if not 1 <= len(title) <= 120 or not 1 <= len(message) <= 1200:
        raise ValueError("Enter a title of 1–120 characters and a message of 1–1200 characters.")
    if festival_id is not None:
        festival = db.session.get(Festival, festival_id)
        if not festival or not festival.is_demo:
            raise ValueError("Choose a valid demonstration festival.")
    try:
        start, end = _parse_local(starts), _parse_local(ends)
    except (ValueError, OverflowError) as exc:
        raise ValueError("Enter valid start and end dates and times in UAE time.") from exc
    if end <= start or end <= int(now_uae().timestamp()):
        raise ValueError("The end must be after the start and in the future.")
    announcement = FestivalAnnouncement(title=title, message=message, festival_id=festival_id,
                                        author_id=author_id, publish_at=start, expires_at=end)
    db.session.add(announcement)
    db.session.commit()
    return announcement


def announcement_card(item, now):
    current = int(now.timestamp())
    state = ("Withdrawn" if item.withdrawn else "Scheduled" if item.publish_at > current
             else "Expired" if item.expires_at <= current else "Published")
    return dict(id=item.id, title=item.title, message=item.message,
                festival=item.festival.name if item.festival else "All Al Dhafra",
                festival_id=item.festival_id, published=uae_label(item.publish_at),
                expires=uae_label(item.expires_at), state=state)


def active_announcements(now=None):
    now = now or now_uae()
    current = int(now.timestamp())
    items = (FestivalAnnouncement.query.filter(FestivalAnnouncement.withdrawn.is_(False),
            FestivalAnnouncement.publish_at <= current, FestivalAnnouncement.expires_at > current)
            .order_by(FestivalAnnouncement.publish_at.desc(), FestivalAnnouncement.id.desc()).limit(50).all())
    return [announcement_card(item, now) for item in items]


def _event(key, title, message, category, endpoint, params=None, action=None):
    return dict(key=key, title=title, message=message, category=category,
                endpoint=endpoint, params=params or {}, action=action or "View details")


def _schedule_start(plan):
    return datetime.combine(plan.visit_date, time.min, tzinfo=UAE) + timedelta(minutes=plan.session_start)


def build_companion(account_id, now=None, origin_id=None):
    """Derive alerts from validated account-owned journeys; no messages are sent."""
    now = now or now_uae()
    if now.tzinfo is None:
        raise ValueError("A timezone-aware clock is required.")
    now = now.astimezone(UAE)
    account = db.session.get(UserAccount, account_id)
    if not account or account.role != "visitor" or account.status != "active":
        raise ValueError("An active visitor account is required.")
    roots = {record.root_demand_id for record in VisitorJourneyOwnership.query.filter_by(account_id=account_id)}
    impact = get_regional_impact() if roots else {"journeys": []}
    journeys = [j for j in impact["journeys"] if j["original_id"] in roots]
    by_id = {d.id: d for d in DemandRequest.query.filter(DemandRequest.id.in_(
        [j["current_id"] for j in journeys])).all()} if journeys else {}
    alerts, upcoming, passed = [], [], []
    counters = dict(requested=0, confirmed=0, recovery=0, completed=0)
    relevant_festival_ids = {origin_id} if isinstance(origin_id, int) else set()
    # Most recent original journey first; state keys change when a provider transfers or updates a request.
    for journey in sorted(journeys, key=lambda j: j["original_id"], reverse=True):
        demand = by_id.get(journey["current_id"])
        if not demand or not demand.athar_pass or demand.athar_pass.status != PASS_STATUS.get(demand.status):
            continue
        relevant_festival_ids.update((demand.source_festival_id, demand.destination_festival_id))
        title, text, category = STATUS[demand.status]
        key = f"journey:{journey['original_id']}:{demand.id}:{demand.status}"
        params = {"token": demand.athar_pass.pass_token}
        alerts.append(_event(key, title, demand.offer.title + " · " + text, category,
                            "main.impact_receipt" if demand.status == "redeemed" else "main.view_pass",
                            params, "View impact receipt" if demand.status == "redeemed" else
                            "Find alternatives" if demand.status in ("unmet", "recovery_proposed") else "View Athar Pass"))
        bucket = ("recovery" if demand.status in ("unmet", "recovery_proposed") else
                  "completed" if demand.status == "redeemed" else demand.status)
        counters[bucket] += 1
        plan = demand.itinerary
        if demand.status != "confirmed" or not plan:
            continue
        starts = _schedule_start(plan)
        ends = datetime.combine(plan.visit_date, time.min, tzinfo=UAE) + timedelta(minutes=plan.session_end)
        card = dict(title=demand.offer.title, provider=demand.offer.business.name, token=demand.athar_pass.pass_token,
                    schedule=plan.schedule_label, departure=plan.planned_departure,
                    arrival=plan.planned_arrival, deadline=plan.latest_finish,
                    date=plan.visit_date.strftime("%d %b %Y"), starts=starts,
                    state="Scheduled window in progress" if starts <= now <= ends else "Upcoming",
                    participants=demand.quantity)
        if ends < now:
            passed.append(card)
        else:
            upcoming.append(card)
            if starts <= now + timedelta(hours=24):
                alerts.append(_event(f"reminder:{journey['original_id']}:{demand.id}:{plan.visit_date.isoformat()}:{plan.session_start}",
                                     "Journey reminder", f"{demand.offer.title} · {plan.schedule_label}. Planned departure from the starting festival: {plan.planned_departure} UAE time on {card['date']}.",
                                     "Schedule", "main.view_pass", params, "Review itinerary"))

    upcoming.sort(key=lambda card: card["starts"])
    passed.sort(key=lambda card: card["starts"], reverse=True)
    passport = passport_data(account_id, impact=impact)
    for community in passport["communities"]:
        if community["stamped"]:
            alerts.append(_event(f"verified-stamp:{community['id']}", "Verified community stamp",
                                 community["name"] + " · Your authorized demo check-in or completed experience is recorded.",
                                 "Passport", "main.visitor_passport",
                                 {"_anchor": f"passport-community-{community['id']}"}, "View stamp"))
    for achievement in passport["achievements"]:
        if achievement["unlocked"]:
            alerts.append(_event("achievement:" + achievement["key"], "Achievement unlocked",
                                 achievement["title"] + " · " + achievement["description"],
                                 "Passport", "main.visitor_passport", action="View achievement"))
    announcements = active_announcements(now)
    # All active messages are in the feed; only region-wide or relevant festival messages enter the account inbox.
    for announcement in announcements:
        if announcement["festival_id"] is None or announcement["festival_id"] in relevant_festival_ids:
            alerts.append(_event(f"announcement:{announcement['id']}", announcement["title"],
                                 announcement["festival"] + " · " + announcement["message"],
                                 "Announcement", "main.festival_announcements",
                                 {"_anchor": f"announcement-{announcement['id']}"}, "Read announcement"))

    # Cap the current-state feed to avoid a long history of obsolete alerts.
    priority = {"Recovery": 0, "Schedule": 1, "Announcement": 2, "Reservation": 3, "Impact": 4, "Passport": 5}
    alerts.sort(key=lambda a: priority[a["category"]])
    alerts = alerts[:50]
    keys = [a["key"] for a in alerts]
    read = {row.notification_key for row in VisitorNotificationRead.query.filter(
        VisitorNotificationRead.account_id == account_id,
        VisitorNotificationRead.notification_key.in_(keys)).all()} if keys else set()
    for alert in alerts:
        alert["unread"] = alert["key"] not in read
    from app.services.itinerary_service import festival_profile
    calendar = []
    for festival in Festival.query.filter_by(is_demo=True).all():
        profile = festival_profile(festival)
        if not profile or profile["last"] < now.date():
            continue
        today = profile["first"] <= now.date() <= profile["last"]
        minute = now.hour * 60 + now.minute
        state = ("Scheduled open" if profile["opens"] <= minute < profile["closes"] else
                 "Not within scheduled hours") if today else "Upcoming festival"
        calendar.append(dict(id=festival.id, name=festival.name, community=festival.community.name,
                             dates=profile["date_label"], hours=profile["hours"], today=today,
                             state=state, first=profile["first"]))
    calendar.sort(key=lambda f: (not f["today"], f["first"], f["name"]))
    return dict(holder=account.display_name, date=now.strftime("%A, %d %B %Y"),
                calendar=calendar[:6],
                alerts=alerts, unread=sum(a["unread"] for a in alerts), announcements=announcements,
                upcoming=upcoming, passed=passed, counts=counters, passport=passport)


def companion_for_request(account_id):
    # Request-local cache shared by header and route; do not cache across accounts or requests.
    key = f"athar.companion.{account_id}"
    if key not in request.environ:
        request.environ[key] = build_companion(account_id, origin_id=session.get("visitor_source_id"))
    return request.environ[key]


def mark_current_read(account_id, supplied_key=None, origin_id=None):
    snapshot = build_companion(account_id, origin_id=origin_id)
    allowed = {a["key"] for a in snapshot["alerts"]}
    if supplied_key is not None:
        if supplied_key not in allowed:
            raise ValueError("This notification is no longer available.")
        allowed = {supplied_key}
    if allowed:
        records = [{"account_id": account_id, "notification_key": key,
                    "read_at": datetime.now(timezone.utc)} for key in allowed]
        db.session.execute(insert(VisitorNotificationRead).values(records).on_conflict_do_nothing(
            index_elements=["account_id", "notification_key"]))
        db.session.commit()
