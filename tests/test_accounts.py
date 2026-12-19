"""Phase 23: default account-mode HTTP authorization and durable visitor ownership."""
import re
from pathlib import Path
import pytest
from flask import Flask, g
from app import db, csrf
from app.models import (Community, Festival, Business, Offer, UserAccount,
                        DemandRequest, VisitorJourneyOwnership)
from app.services.account_service import create_account

PASSWORD = "test-only-long-password"


@pytest.fixture
def accounts():
    app = Flask(__name__, template_folder=str(Path(__file__).resolve().parents[1] / "app" / "templates"))
    app.config.update(SQLALCHEMY_DATABASE_URI="sqlite:///:memory:", TESTING=True,
                      SECRET_KEY="account-tests-only", ATHAR_LEGACY_DEMO=False)
    db.init_app(app)
    @app.before_request
    def reset_test_csrf_cache():
        g.pop("csrf_token", None)
        g.pop("csrf_valid", None)
    csrf.init_app(app)
    from app.routes import main
    app.register_blueprint(main)
    with app.app_context():
        db.create_all()
        a, b = Community(name="Liwa"), Community(name="Madinat Zayed")
        source = Festival(name="Liwa International Festival", community=a)
        destination = Festival(name="Al Dhafra Festival", community=b)
        one = Business(name="Provider One", community=b)
        two = Business(name="Provider Two", community=b)
        offer = Offer(title="Test Heritage Workshop", business=one, festival=destination,
                      price_fils=7500, total_capacity=20, reserved_capacity=0, active=True)
        db.session.add_all([source, destination, one, two, offer])
        db.session.commit()
        admin = create_account("admin@example.test", "Demo Admin", PASSWORD, "admin")
        visitor = create_account("visitor@example.test", "Demo Visitor", PASSWORD, "visitor")
        other = create_account("other@example.test", "Other Visitor", PASSWORD, "visitor")
        provider = create_account("one@example.test", "Provider One", PASSWORD, "business", one.id)
        outsider = create_account("two@example.test", "Provider Two", PASSWORD, "business", two.id)
        provider.status = outsider.status = "active"
        db.session.commit()
        yield app, source, offer, one, two, visitor, other, admin
        db.session.remove()
        db.drop_all()


def token(response):
    match = re.search(r'name="csrf_token"\s+value="([^"]+)"', response.get_data(as_text=True))
    assert match, response.status_code
    return match.group(1)


def login(client, role, email, password=PASSWORD):
    path = f"/login/{role}"
    return client.post(path, data={"email": email, "password": password,
                                  "csrf_token": token(client.get(path))})


def booking(client, source, offer):
    page = client.get(f"/offers/{offer.id}")
    response = client.post("/demand", data={"source_festival_id": source.id, "offer_id": offer.id,
                                         "quantity": 2, "consent": "yes", "csrf_token": token(page)})
    assert response.status_code in (302, 303)
    assert "/pass/" in response.location
    return response.location


def test_guest_can_browse_but_not_access_private_workspace(accounts):
    app, *_ = accounts
    client = app.test_client()
    assert client.get("/festivals").status_code == 200
    assert "/login/visitor" in client.get("/journey").location
    assert "/login/business" in client.get("/business/dashboard").location
    assert "/login/business" in client.get("/intelligence").location
    assert "/login/admin" in client.get("/admin").location
    assert b"ECONOMIC TRACEABILITY" in client.get("/insights").data
    assert b'aria-label="Economic journey table' not in client.get("/insights").data


def test_registration_stores_hash_and_rejects_duplicate_or_admin(accounts):
    app, *_ = accounts
    client = app.test_client()
    path = "/register/visitor"
    data = {"name": "New Visitor", "email": "New@example.test", "password": PASSWORD,
            "csrf_token": token(client.get(path))}
    assert client.post(path, data=data).status_code == 303
    record = UserAccount.query.filter_by(email="new@example.test").one()
    assert record.password_hash != PASSWORD
    assert record.role == "visitor"
    assert client.post(path, data=data).status_code == 400
    assert client.get("/register/admin").status_code == 404


def test_business_application_requires_admin_approval(accounts):
    app, _, _, one, two, *_ = accounts
    # Free the second provider to test the approval path without a duplicate assignment.
    UserAccount.query.filter_by(email="two@example.test").one().status = "disabled"
    db.session.commit()
    applicant = app.test_client()
    path = "/register/business"
    response = applicant.post(path, data={"name": "Applicant", "email": "applicant@example.test",
                                         "password": PASSWORD, "business_id": two.id,
                                         "csrf_token": token(applicant.get(path))})
    assert response.status_code == 303
    record = UserAccount.query.filter_by(email="applicant@example.test").one()
    assert record.status == "pending"
    assert login(applicant, "business", record.email).status_code == 400
    admin = app.test_client()
    assert login(admin, "admin", "admin@example.test").status_code == 303
    assert admin.post(f"/admin/accounts/{record.id}", data={"action": "approve",
                      "csrf_token": token(admin.get("/admin"))}).status_code == 303
    assert login(applicant, "business", record.email).status_code == 303
    assert applicant.get("/business/dashboard").status_code == 200
    assert admin.post(f"/admin/accounts/{record.id}", data={"action": "disable",
                      "csrf_token": token(admin.get("/admin"))}).status_code == 303
    assert applicant.get("/business/dashboard").status_code == 303


def test_role_and_provider_isolation(accounts):
    app, _, _, one, two, *_ = accounts
    client = app.test_client()
    assert login(client, "business", "visitor@example.test").status_code == 400
    assert login(client, "business", "one@example.test").status_code == 303
    assert client.get("/business/dashboard").status_code == 200
    assert client.get(f"/business/dashboard?business_id={two.id}").status_code == 403
    assert client.get("/journey").status_code == 403
    assert client.get("/admin").status_code == 403
    assert client.get("/intelligence").status_code == 200
    assert b"Your business opportunities" in client.get("/intelligence").data


def test_visitor_journey_is_private_and_persistent(accounts):
    app, source, offer, *_ = accounts
    owner = app.test_client()
    assert login(owner, "visitor", "visitor@example.test").status_code == 303
    url = booking(owner, source, offer)
    assert owner.get(url).status_code == 200
    assert VisitorJourneyOwnership.query.count() == 1
    other = app.test_client()
    assert login(other, "visitor", "other@example.test").status_code == 303
    assert other.get(url).status_code == 404
    assert other.get(url + "/qr").status_code == 404
    assert other.get(url + "/receipt").status_code == 404
    assert other.post(url + "/recover", data={"csrf_token": token(other.get("/account"))}).status_code == 404
    assert b"Test Heritage Workshop" not in other.get("/journey").data
    owner.post("/logout", data={"csrf_token": token(owner.get("/account"))})
    assert owner.get(url).status_code == 303
    fresh = app.test_client()
    assert login(fresh, "visitor", "visitor@example.test").status_code == 303
    assert b"Test Heritage Workshop" in fresh.get("/journey").data
    assert fresh.get(url).status_code == 200


def test_provider_cannot_modify_another_provider_request(accounts):
    app, source, offer, one, two, *_ = accounts
    visitor = app.test_client()
    login(visitor, "visitor", "visitor@example.test")
    booking(visitor, source, offer)
    demand = DemandRequest.query.one()
    wrong = app.test_client()
    login(wrong, "business", "two@example.test")
    page = wrong.get("/account")
    assert wrong.post(f"/business/reservation/{demand.id}",
                      data={"action": "confirm", "csrf_token": token(page)}).status_code == 403
    right = app.test_client()
    login(right, "business", "one@example.test")
    page = right.get("/business/dashboard")
    assert right.post(f"/business/reservation/{demand.id}",
                      data={"action": "confirm", "csrf_token": token(page)}).status_code == 302
    assert demand.status == "confirmed"


def test_csrf_and_legacy_bypass_denied(accounts):
    app, _, _, one, *_ = accounts
    client = app.test_client()
    assert client.post("/login/visitor", data={"email": "visitor@example.test", "password": PASSWORD}).status_code == 400
    csrf_token = token(client.get("/login/business"))
    assert client.post("/business/login", data={"business_id": one.id, "password": PASSWORD,
                                               "csrf_token": csrf_token}).status_code == 403


def test_logout_revokes_server_side_session(accounts):
    app, *_ = accounts
    client = app.test_client()
    login(client, "visitor", "visitor@example.test")
    copied = client.get_cookie("session").value
    assert client.post("/logout", data={"csrf_token": token(client.get("/account"))}).status_code == 303
    replay = app.test_client()
    replay.set_cookie("session", copied)
    assert replay.get("/journey").status_code == 303


# Phase 24: personalized passport and evidence-based achievements.
def test_passport_requires_visitor_account(accounts):
    app, *_ = accounts
    guest = app.test_client()
    assert "/login/visitor" in guest.get("/passport").location
    provider = app.test_client()
    login(provider, "business", "one@example.test")
    assert provider.get("/passport").status_code == 403
    assert provider.post("/passport/stamp/1", data={"explored": "yes",
                         "csrf_token": token(provider.get("/account"))}).status_code == 403


def test_self_declared_exploration_never_unlocks_gold(accounts):
    from app.models import CommunityPassportStamp
    from app.services.passport_service import passport_data, PILOT_COMMUNITIES
    app, _, _, _, _, visitor, *_ = accounts
    for name in PILOT_COMMUNITIES:
        if not Community.query.filter_by(name=name).first():
            db.session.add(Community(name=name))
    db.session.commit()
    client = app.test_client()
    login(client, "visitor", "visitor@example.test")
    assert b"Explorer Passport" in client.get("/passport").data
    csrf_value = token(client.get("/account"))
    for index, name in enumerate(PILOT_COMMUNITIES, 1):
        community = Community.query.filter_by(name=name).one()
        response = client.post(f"/passport/stamp/{community.id}",
                               data={"explored": "yes", "csrf_token": csrf_value})
        assert response.status_code == 303
        progress = passport_data(visitor.id)
        assert progress["count"] == 0
        assert progress["explored_count"] == index
        assert progress["tier"] == "Explorer"
    response = client.post(f"/passport/stamp/{community.id}",
                           data={"explored": "yes", "csrf_token": csrf_value})
    assert response.status_code == 303
    assert CommunityPassportStamp.query.count() == 6
    page = client.get("/passport")
    assert b"Explorer Passport" in page.data
    assert b"Golden Circle" in page.data
    assert b'data-achievement="ambassador" data-unlocked="false"' in page.data
    assert client.get("/golden-circle/certificate").status_code == 403


def test_passport_stamps_persist_and_are_isolated(accounts):
    from app.services.passport_service import passport_data
    app, source, _, _, _, visitor, other, _ = accounts
    owner = app.test_client()
    login(owner, "visitor", "visitor@example.test")
    owner.post(f"/passport/stamp/{source.community_id}", data={"explored": "yes",
               "csrf_token": token(owner.get("/account")), "account_id": other.id})
    assert passport_data(visitor.id)["count"] == 0
    assert passport_data(visitor.id)["explored_count"] == 1
    assert passport_data(other.id)["explored_count"] == 0
    owner.post("/logout", data={"csrf_token": token(owner.get("/account"))})
    fresh = app.test_client()
    login(fresh, "visitor", "visitor@example.test")
    assert b"Exploration recorded" in fresh.get("/passport").data
    assert b"Explorer Passport" in fresh.get("/passport").data
    unrelated = app.test_client()
    login(unrelated, "visitor", "other@example.test")
    assert b"Explorer Passport" in unrelated.get("/passport").data


def test_stamp_requires_valid_community_acknowledgment_and_csrf(accounts):
    from app.models import CommunityPassportStamp
    app, source, *_ = accounts
    client = app.test_client()
    login(client, "visitor", "visitor@example.test")
    value = token(client.get("/account"))
    assert client.post(f"/passport/stamp/{source.community_id}", data={"explored": "yes"}).status_code == 400
    assert client.post(f"/passport/stamp/{source.community_id}", data={"csrf_token": value}).status_code == 400
    extra = Community(name="Outside Pilot")
    db.session.add(extra)
    db.session.commit()
    assert client.post(f"/passport/stamp/{extra.id}", data={"explored": "yes", "csrf_token": value}).status_code == 404
    assert CommunityPassportStamp.query.count() == 0


def test_completion_earns_destination_stamp_not_confirmation(accounts):
    from app.services.passport_service import passport_data
    from app.services.demand_service import create_demand
    from app.services.reservation_service import process_reservation
    from app.services.redemption_service import redeem_pass
    app, source, offer, one, _, visitor, other, _ = accounts
    demand, athar_pass = create_demand(source.id, offer.id, 2, True, visitor_account_id=visitor.id)
    process_reservation(demand.id, one.id, "confirm")
    initial = passport_data(visitor.id)
    assert initial["count"] == 0
    assert not next(a for a in initial["achievements"] if a["key"] == "local")["unlocked"]
    redeem_pass(athar_pass.pass_token, one.id)
    after = passport_data(visitor.id)
    assert after["count"] == 1 and after["completed_count"] == 1
    destination = next(c for c in after["communities"] if c["name"] == "Madinat Zayed")
    assert destination["stamped"] and destination["completed"] and not destination["declared"]
    assert not next(c for c in after["communities"] if c["name"] == "Liwa")["stamped"]
    assert next(a for a in after["achievements"] if a["key"] == "local")["unlocked"]
    assert passport_data(other.id)["completed_count"] == 0


def test_recovery_achievement_requires_completed_replacement(accounts):
    from app.services.passport_service import passport_data
    from app.services.demand_service import create_demand
    from app.services.reservation_service import process_reservation
    from app.services.recovery_transfer_service import accept_recovery
    from app.services.redemption_service import redeem_pass
    from app.models import AtharPass
    app, source, offer, one, two, visitor, *_ = accounts
    alternative = Offer(title=offer.title, category=offer.category, business=two, festival=offer.festival,
                        price_fils=7500, total_capacity=20, reserved_capacity=0, active=True)
    db.session.add(alternative)
    db.session.commit()
    demand, original = create_demand(source.id, offer.id, 2, True, visitor_account_id=visitor.id)
    process_reservation(demand.id, one.id, "decline")
    replacement_token = accept_recovery(original.pass_token, alternative.id, 15000)
    replacement = AtharPass.query.filter_by(pass_token=replacement_token).one()
    process_reservation(replacement.demand_request_id, two.id, "confirm")
    assert passport_data(visitor.id)["recovered_count"] == 0
    redeem_pass(replacement_token, two.id)
    progress = passport_data(visitor.id)
    assert progress["completed_count"] == progress["recovered_count"] == 1
    assert next(a for a in progress["achievements"] if a["key"] == "recovery")["unlocked"]


def test_discovery_badge_is_account_scoped(accounts):
    from app.services.discovery_service import register_interest
    from app.services.passport_service import passport_data
    app, source, offer, _, _, visitor, other, _ = accounts
    register_interest(source.id, offer.business.community_id, "pottery", 2, "75",
                      True, f"account:{visitor.id:032x}")
    assert next(a for a in passport_data(visitor.id)["achievements"] if a["key"] == "opportunity")["unlocked"]
    assert not next(a for a in passport_data(other.id)["achievements"] if a["key"] == "opportunity")["unlocked"]


def test_unverified_completion_does_not_unlock_badge(accounts):
    from app.services.demand_service import create_demand
    from app.services.passport_service import passport_data
    app, source, offer, _, _, visitor, *_ = accounts
    demand, athar_pass = create_demand(source.id, offer.id, 1, True, visitor_account_id=visitor.id)
    # Missing a validated transaction, even though status fields say completed.
    demand.status = athar_pass.status = "redeemed"
    db.session.commit()
    assert passport_data(visitor.id)["completed_count"] == 0
    assert passport_data(visitor.id)["count"] == 0


# Phase 25: visitor companion, account-scoped alerts and scheduled demo announcements.
def test_today_after_login_and_companion_role_guard(accounts):
    app, *_ = accounts
    guest = app.test_client()
    assert "/login/visitor" in guest.get("/today").location
    assert "/login/visitor" in guest.get("/notifications").location
    assert guest.get("/announcements").status_code == 200
    visitor = app.test_client()
    assert "/today" in login(visitor, "visitor", "visitor@example.test").location
    assert visitor.get("/today").status_code == 200
    assert b"Welcome, Demo Visitor." in visitor.get("/today").data
    assert visitor.get("/").location.endswith("/today")
    assert visitor.get("/admin/announcements").status_code == 403
    business = app.test_client()
    login(business, "business", "one@example.test")
    assert business.get("/notifications").status_code == 403
    assert business.get("/admin/announcements").status_code == 403


def test_alert_status_changes_and_read_state_persist(accounts):
    from app.services.companion_service import build_companion
    from app.services.reservation_service import process_reservation
    app, source, offer, one, _, visitor, other, _ = accounts
    client = app.test_client()
    login(client, "visitor", "visitor@example.test")
    booking(client, source, offer)
    demand = DemandRequest.query.one()
    initial = build_companion(visitor.id)
    assert any(a["title"] == "Reservation requested" and a["unread"] for a in initial["alerts"])
    assert build_companion(other.id)["unread"] == 0
    page = client.get("/notifications")
    assert b"Reservation requested" in page.data
    response = client.post("/notifications/read", data={"action": "all", "csrf_token": token(page)})
    assert response.status_code == 303
    assert build_companion(visitor.id)["unread"] == 0
    process_reservation(demand.id, one.id, "confirm")
    updated = build_companion(visitor.id)
    assert any(a["title"] == "Reservation confirmed" and a["unread"] for a in updated["alerts"])
    assert not any(a["title"] == "Reservation requested" for a in updated["alerts"])
    assert build_companion(other.id)["unread"] == 0
    fresh = app.test_client()
    login(fresh, "visitor", "visitor@example.test")
    assert b"Reservation confirmed" in fresh.get("/notifications").data
    assert b"1 unread" in fresh.get("/notifications").data


def test_alert_read_does_not_accept_another_accounts_key(accounts):
    from app.models import VisitorNotificationRead
    from app.services.companion_service import build_companion
    app, source, offer, _, _, visitor, other, _ = accounts
    owner = app.test_client()
    login(owner, "visitor", "visitor@example.test")
    booking(owner, source, offer)
    key = next(a["key"] for a in build_companion(visitor.id)["alerts"] if a["category"] == "Reservation")
    client = app.test_client()
    login(client, "visitor", "other@example.test")
    value = token(client.get("/account"))
    assert client.post("/notifications/read", data={"action": "one", "key": key,
                       "csrf_token": value}).status_code == 303
    assert VisitorNotificationRead.query.filter_by(account_id=other.id).count() == 0
    assert any(a["key"] == key and a["unread"] for a in build_companion(visitor.id)["alerts"])
    assert client.post("/notifications/read", data={"action": "all"}).status_code == 400


def test_passport_badge_creates_personal_unread_notification(accounts):
    from app.services.companion_service import build_companion
    app, source, _, _, _, visitor, other, _ = accounts
    client = app.test_client()
    login(client, "visitor", "visitor@example.test")
    client.post(f"/passport/stamp/{source.community_id}", data={"explored": "yes",
                "csrf_token": token(client.get("/account"))})
    alert = next(a for a in build_companion(visitor.id)["alerts"] if a["key"] == "achievement:first")
    assert alert["unread"] and "First Step" in alert["message"]
    assert not any(a["key"] == "achievement:first" for a in build_companion(other.id)["alerts"])
    page = client.get("/notifications")
    client.post("/notifications/read", data={"action": "one", "key": alert["key"], "csrf_token": token(page)})
    assert not next(a for a in build_companion(visitor.id)["alerts"] if a["key"] == alert["key"])["unread"]


def test_admin_publish_and_withdraw_announcements(accounts):
    from datetime import timedelta
    from app.models import FestivalAnnouncement
    from app.services.companion_service import now_uae, build_companion
    app, _, _, _, _, visitor, other, _ = accounts
    admin = app.test_client()
    login(admin, "admin", "admin@example.test")
    path = "/admin/announcements"
    now = now_uae()
    fmt = "%Y-%m-%dT%H:%M"
    response = admin.post(path, data={"title": "Demo craft update", "message": "Illustrative regional notice",
                                     "starts": (now-timedelta(minutes=5)).strftime(fmt),
                                     "ends": (now+timedelta(hours=3)).strftime(fmt),
                                     "csrf_token": token(admin.get(path))})
    assert response.status_code == 303
    item = FestivalAnnouncement.query.one()
    assert b"Demo craft update" in app.test_client().get("/announcements").data
    assert any(a["title"] == item.title for a in build_companion(visitor.id)["alerts"])
    assert any(a["title"] == item.title for a in build_companion(other.id)["alerts"])
    response = admin.post(f"{path}/{item.id}/withdraw", data={"csrf_token": token(admin.get(path))})
    assert response.status_code == 303
    assert b"Demo craft update" not in app.test_client().get("/announcements").data
    assert not any(a["title"] == item.title for a in build_companion(visitor.id)["alerts"])


def test_announcement_time_window_and_festival_relevance(accounts):
    from datetime import timedelta
    from app.services.companion_service import now_uae, publish_announcement, active_announcements, build_companion
    app, source, offer, _, _, visitor, other, admin = accounts
    now = now_uae()
    fmt = "%Y-%m-%dT%H:%M"
    upcoming = publish_announcement(admin.id, "Later notice", "Demonstration notice",
                                    source.id, (now+timedelta(hours=1)).strftime(fmt),
                                    (now+timedelta(hours=3)).strftime(fmt))
    assert not active_announcements(now)
    assert active_announcements(now+timedelta(hours=2))[0]["id"] == upcoming.id
    assert not active_announcements(now+timedelta(hours=4))
    assert not any(a["category"] == "Announcement" for a in build_companion(other.id, now+timedelta(hours=2))["alerts"])
    assert any(a["category"] == "Announcement" for a in build_companion(visitor.id, now+timedelta(hours=2), origin_id=source.id)["alerts"])


def test_announcement_admin_validation(accounts):
    from datetime import timedelta
    from app.services.companion_service import now_uae
    from app.models import FestivalAnnouncement
    app, *_ = accounts
    admin = app.test_client()
    login(admin, "admin", "admin@example.test")
    path = "/admin/announcements"
    now = now_uae()
    fmt = "%Y-%m-%dT%H:%M"
    data = dict(title="Invalid window", message="Test", starts=(now+timedelta(hours=2)).strftime(fmt),
                ends=(now+timedelta(hours=1)).strftime(fmt))
    assert admin.post(path, data=data).status_code == 400
    data["csrf_token"] = token(admin.get(path))
    assert admin.post(path, data=data).status_code == 400
    assert FestivalAnnouncement.query.count() == 0


def test_today_reminder_uses_uae_schedule_not_host_clock(accounts):
    from datetime import datetime
    from app.models import RequestItinerary
    from app.services.companion_service import UAE, build_companion
    from app.services.demand_service import create_demand
    from app.services.reservation_service import process_reservation
    app, source, offer, one, _, visitor, *_ = accounts
    demand, _ = create_demand(source.id, offer.id, 2, True, visitor_account_id=visitor.id)
    process_reservation(demand.id, one.id, "confirm")
    # Fixture represents a formerly accepted dated itinerary.
    db.session.add(RequestItinerary(demand_request_id=demand.id, visit_date=datetime(2026,12,18).date(),
        arrival=630, leave_origin=780, deadline=1050, session_start=930, session_end=990,
        travel_minutes=60, buffer_minutes=15))
    db.session.commit()
    morning = build_companion(visitor.id, datetime(2026,12,18,11,0,tzinfo=UAE))
    assert morning["upcoming"][0]["departure"] == "13:00"
    assert "15:30" in morning["upcoming"][0]["schedule"]
    assert any(a["category"] == "Schedule" for a in morning["alerts"])
    assert {f["name"] for f in morning["calendar"] if f["today"]} == {"Liwa International Festival", "Al Dhafra Festival"}
    evening = build_companion(visitor.id, datetime(2026,12,18,18,0,tzinfo=UAE))
    assert not evening["upcoming"] and len(evening["passed"]) == 1
    assert not any(a["category"] == "Schedule" for a in evening["alerts"])


# Phase 26: staff-verified stamps and post-Golden missions.
def _request_checkin(client, community_id):
    response = client.post(f"/passport/checkin/{community_id}", data={
        "request_checkin": "yes", "csrf_token": token(client.get("/account"))})
    assert response.status_code == 200, response.get_data(as_text=True)
    assert b"data:image/png;base64," in response.data
    match = re.search(r'id="checkin-code"[^>]*>([A-Za-z0-9_-]{32})</code>', response.get_data(as_text=True))
    assert match
    return match.group(1)


def _staff_checkin(client, community_id, raw, **overrides):
    fields = dict(community_id=community_id, code=raw, attested="yes",
                  csrf_token=token(client.get("/business/check-in")))
    fields.update(overrides)
    return client.post("/business/check-in", data=fields)


def _ensure_pilot_communities():
    from app.services.passport_service import PILOT_COMMUNITIES
    for name in PILOT_COMMUNITIES:
        if not Community.query.filter_by(name=name).first():
            db.session.add(Community(name=name))
    db.session.commit()
    return [Community.query.filter_by(name=name).one() for name in PILOT_COMMUNITIES]


def test_staff_verified_checkin_is_private_audited_and_single_use(accounts):
    from app.models import CommunityCheckInChallenge, VerifiedCommunityStamp
    from app.services.passport_service import passport_data
    app, _, _, one, _, visitor, other, _ = accounts
    client = app.test_client()
    login(client, "visitor", "visitor@example.test")
    raw = _request_checkin(client, one.community_id)
    challenge = CommunityCheckInChallenge.query.one()
    assert challenge.token_hash != raw and len(challenge.token_hash) == 64
    assert passport_data(visitor.id)["count"] == 0
    staff = app.test_client()
    login(staff, "business", "one@example.test")
    assert _staff_checkin(staff, one.community_id, raw).status_code == 303
    stamp = VerifiedCommunityStamp.query.one()
    assert stamp.account_id == visitor.id and stamp.community_id == one.community_id
    assert stamp.validator_account_id == UserAccount.query.filter_by(email="one@example.test").one().id
    assert stamp.validator_business_id == one.id and stamp.challenge_id == challenge.id
    assert challenge.consumed_at is not None
    assert passport_data(visitor.id)["count"] == 1
    assert passport_data(other.id)["count"] == 0
    assert _staff_checkin(staff, one.community_id, raw).status_code == 400
    assert VerifiedCommunityStamp.query.count() == 1
    assert b"Bronze Passport" in client.get("/passport").data
    assert b"Demo Visitor" in staff.get("/business/check-in").data


def test_wrong_community_cannot_be_validated_by_business(accounts):
    from app.models import VerifiedCommunityStamp
    app, source, _, one, *_ = accounts
    client = app.test_client()
    login(client, "visitor", "visitor@example.test")
    raw = _request_checkin(client, source.community_id)
    staff = app.test_client()
    login(staff, "business", "one@example.test")
    assert _staff_checkin(staff, one.community_id, raw).status_code == 400
    assert _staff_checkin(staff, source.community_id, raw).status_code == 400
    assert VerifiedCommunityStamp.query.count() == 0
    admin = app.test_client()
    login(admin, "admin", "admin@example.test")
    assert _staff_checkin(admin, source.community_id, raw).status_code == 303
    assert VerifiedCommunityStamp.query.one().validator_business_id is None


def test_expired_replaced_and_invalid_codes_cannot_verify(accounts):
    import time
    from app.models import CommunityCheckInChallenge, VerifiedCommunityStamp
    app, _, _, one, _, visitor, *_ = accounts
    visitor_client = app.test_client()
    login(visitor_client, "visitor", "visitor@example.test")
    first = _request_checkin(visitor_client, one.community_id)
    second = _request_checkin(visitor_client, one.community_id)
    records = CommunityCheckInChallenge.query.order_by(CommunityCheckInChallenge.id).all()
    assert records[0].revoked_at is not None
    records[1].expires_at = int(time.time()) - 1
    db.session.commit()
    staff = app.test_client()
    login(staff, "business", "one@example.test")
    for raw in (first, second, "not-a-valid-code"):
        assert _staff_checkin(staff, one.community_id, raw).status_code == 400
    assert VerifiedCommunityStamp.query.count() == 0


def test_checkin_requires_staff_role_consent_and_csrf(accounts):
    from app.models import VerifiedCommunityStamp
    app, _, _, one, *_ = accounts
    client = app.test_client()
    login(client, "visitor", "visitor@example.test")
    raw = _request_checkin(client, one.community_id)
    assert client.get("/business/check-in").status_code == 403
    assert client.post("/business/check-in", data={"community_id": one.community_id,"code":raw,
                   "attested":"yes","csrf_token":token(client.get("/account"))}).status_code == 403
    staff = app.test_client()
    login(staff, "business", "one@example.test")
    assert staff.post(f"/passport/checkin/{one.community_id}",data={"request_checkin":"yes",
                      "csrf_token":token(staff.get("/account"))}).status_code == 403
    assert staff.post("/business/check-in",data={"community_id":one.community_id,"code":raw,"attested":"yes"}).status_code == 400
    assert _staff_checkin(staff, one.community_id, raw, attested="no").status_code == 400
    assert VerifiedCommunityStamp.query.count() == 0


def test_verified_six_unlock_golden_circle_and_certificate(accounts):
    from app.models import VerifiedCommunityStamp
    from app.services.passport_service import passport_data
    app, _, _, _, _, visitor, other, _ = accounts
    communities = _ensure_pilot_communities()
    client = app.test_client()
    login(client, "visitor", "visitor@example.test")
    admin = app.test_client()
    login(admin, "admin", "admin@example.test")
    for index, community in enumerate(communities, 1):
        raw = _request_checkin(client, community.id)
        assert _staff_checkin(admin, community.id, raw).status_code == 303
        progress = passport_data(visitor.id)
        assert progress["count"] == index
        assert progress["tier"] == ("Bronze" if index <= 2 else "Silver" if index <= 5 else "Golden")
        if index != 6:
            assert client.get("/golden-circle/certificate").status_code == 403
    assert VerifiedCommunityStamp.query.count() == 6
    assert b"Golden Passport" in client.get("/passport").data
    assert b"Golden Impact Missions" in client.get("/golden-circle").data
    certificate = client.get("/golden-circle/certificate")
    assert certificate.status_code == 200
    assert b"Al Dhafra Ambassador" in certificate.data and b"Demo Visitor" in certificate.data
    other_client = app.test_client()
    login(other_client, "visitor", "other@example.test")
    assert passport_data(other.id)["count"] == 0
    assert other_client.get("/golden-circle/certificate").status_code == 403


def test_completion_and_staff_checkin_do_not_duplicate_stamp(accounts):
    from app.services.checkin_service import issue_checkin, validate_checkin, CheckInError
    from app.services.demand_service import create_demand
    from app.services.reservation_service import process_reservation
    from app.services.redemption_service import redeem_pass
    from app.services.passport_service import passport_data
    app, source, offer, one, _, visitor, _, admin = accounts
    demand, athar_pass = create_demand(source.id, offer.id, 1, True, visitor_account_id=visitor.id)
    raw, _ = issue_checkin(visitor.id, one.community_id)
    process_reservation(demand.id, one.id, "confirm")
    redeem_pass(athar_pass.pass_token, one.id)
    assert passport_data(visitor.id)["count"] == 1
    with pytest.raises(CheckInError):
        validate_checkin(admin.id, one.community_id, raw)
    with pytest.raises(CheckInError):
        issue_checkin(visitor.id, one.community_id)


def test_disabled_operator_cannot_validate_checkin(accounts):
    from app.models import VerifiedCommunityStamp
    from app.services.checkin_service import issue_checkin, validate_checkin, CheckInError
    app, _, _, one, _, visitor, *_ = accounts
    raw, _ = issue_checkin(visitor.id, one.community_id)
    staff = UserAccount.query.filter_by(email="one@example.test").one()
    staff.status = "disabled"
    db.session.commit()
    with pytest.raises(CheckInError):
        validate_checkin(staff.id, one.community_id, raw)
    assert VerifiedCommunityStamp.query.count() == 0


def test_golden_missions_need_activity_after_golden_status(accounts):
    from datetime import timedelta, datetime, timezone
    from app.models import DiscoveryInterest, ReverseTourismInterest
    from app.services.checkin_service import issue_checkin, validate_checkin
    from app.services.passport_service import passport_data
    from app.services.demand_service import create_demand
    from app.services.reservation_service import process_reservation
    from app.services.redemption_service import redeem_pass
    from app.services.discovery_service import register_interest
    from app.services.reverse_tourism_service import register_future_interest
    app, source, offer, one, _, visitor, _, admin = accounts
    key = f"account:{visitor.id:032x}"
    # Prior consent is deliberately not counted as a post-Golden mission.
    register_interest(source.id, one.community_id, "pottery", 1, "55", True, key)
    old = DiscoveryInterest.query.one()
    old.created_at = datetime.now(timezone.utc) - timedelta(days=1)
    db.session.commit()
    for community in _ensure_pilot_communities():
        raw, _ = issue_checkin(visitor.id, community.id)
        validate_checkin(admin.id, community.id, raw)
    assert passport_data(visitor.id)["missions_done"] == 0
    demand, athar_pass = create_demand(source.id, offer.id, 1, True, visitor_account_id=visitor.id)
    process_reservation(demand.id, one.id, "confirm")
    redeem_pass(athar_pass.pass_token, one.id)
    register_interest(source.id, one.community_id, "maritime", 1, "66", True, key)
    # Use a timestamp after all six attestations to make the second-resolution SQL default deterministic.
    later = DiscoveryInterest.query.filter_by(experience_key="maritime").one()
    later.created_at = datetime.now(timezone.utc) + timedelta(seconds=1)
    db.session.commit()
    assert passport_data(visitor.id)["missions_done"] == 2
    from app.services.reverse_tourism_service import HOME_CITIES, INTEREST_CATEGORIES, FREQUENCIES
    # Use the actual defined catalog labels.
    register_future_interest(source.id, next(iter(HOME_CITIES)), next(iter(INTEREST_CATEGORIES)), next(iter(FREQUENCIES)), "50", True, key)
    assert passport_data(visitor.id)["missions_done"] == 3
