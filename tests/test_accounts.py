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


def test_passport_progress_gold_and_duplicate_stamps(accounts):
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
        assert progress["count"] == index
        assert progress["tier"] == ("Bronze" if index <= 2 else "Silver" if index <= 5 else "Golden")
    response = client.post(f"/passport/stamp/{community.id}",
                           data={"explored": "yes", "csrf_token": csrf_value})
    assert response.status_code == 303
    assert CommunityPassportStamp.query.count() == 6
    page = client.get("/passport")
    assert b"Golden Passport" in page.data
    assert b"Al Dhafra Ambassador" in page.data
    assert b'data-achievement="ambassador" data-unlocked="true"' in page.data


def test_passport_stamps_persist_and_are_isolated(accounts):
    from app.services.passport_service import passport_data
    app, source, _, _, _, visitor, other, _ = accounts
    owner = app.test_client()
    login(owner, "visitor", "visitor@example.test")
    owner.post(f"/passport/stamp/{source.community_id}", data={"explored": "yes",
               "csrf_token": token(owner.get("/account")), "account_id": other.id})
    assert passport_data(visitor.id)["count"] == 1
    assert passport_data(other.id)["count"] == 0
    owner.post("/logout", data={"csrf_token": token(owner.get("/account"))})
    fresh = app.test_client()
    login(fresh, "visitor", "visitor@example.test")
    assert b"Bronze Passport" in fresh.get("/passport").data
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
