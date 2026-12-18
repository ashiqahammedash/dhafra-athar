import pytest

from flask import Flask

from app import db

from app.models import (
    Community,
    Festival,
    Business,
    Offer
)

from app.services.demand_service import create_demand

from app.services.reservation_service import (
    process_reservation,
    ReservationError
)


@pytest.fixture
def scenario():

    app = Flask(__name__)

    app.config["SQLALCHEMY_DATABASE_URI"] = (
        "sqlite:///:memory:"
    )

    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    db.init_app(app)

    with app.app_context():

        db.create_all()

        liwa = Community(name="Liwa")

        madinat = Community(name="Madinat Zayed")

        db.session.add_all([liwa, madinat])
        db.session.flush()

        source = Festival(
            name="Liwa International Festival",
            community_id=liwa.id
        )

        destination = Festival(
            name="Al Dhafra Festival",
            community_id=madinat.id
        )

        artisan = Business(
            name="Demo Sadu Artisan",
            community_id=madinat.id
        )

        other_business = Business(
            name="Other Demo Business",
            community_id=madinat.id
        )

        db.session.add_all([
            source, destination,
            artisan, other_business
        ])

        db.session.flush()

        offer = Offer(
            title="Traditional Sadu Weaving Workshop",
            category="Heritage",
            business_id=artisan.id,
            festival_id=destination.id,
            price_fils=7500,
            total_capacity=2,
            reserved_capacity=0,
            active=True
        )

        db.session.add(offer)
        db.session.commit()

        yield source, artisan, other_business, offer

        db.session.remove()
        db.drop_all()


def test_successful_confirmation(scenario):

    source, artisan, other, offer = scenario

    demand, athar_pass = create_demand(
        source.id, offer.id, 2, True
    )

    result = process_reservation(
        demand.id, artisan.id, "confirm"
    )

    assert result == "confirmed"
    assert demand.status == "confirmed"
    assert athar_pass.status == "confirmed"
    assert offer.reserved_capacity == 2


def test_duplicate_confirmation(scenario):

    source, artisan, other, offer = scenario

    demand, athar_pass = create_demand(
        source.id, offer.id, 2, True
    )

    process_reservation(
        demand.id, artisan.id, "confirm"
    )

    with pytest.raises(ReservationError):

        process_reservation(
            demand.id, artisan.id, "confirm"
        )

    assert offer.reserved_capacity == 2


def test_capacity_shortage(scenario):

    source, artisan, other, offer = scenario

    first, first_pass = create_demand(
        source.id, offer.id, 2, True
    )

    second, second_pass = create_demand(
        source.id, offer.id, 2, True
    )

    process_reservation(
        first.id, artisan.id, "confirm"
    )

    result = process_reservation(
        second.id, artisan.id, "confirm"
    )

    assert result == "unmet"
    assert second.status == "unmet"
    assert second_pass.status == "pending_recovery"
    assert offer.reserved_capacity == 2


def test_business_decline(scenario):

    source, artisan, other, offer = scenario

    demand, athar_pass = create_demand(
        source.id, offer.id, 2, True
    )

    result = process_reservation(
        demand.id, artisan.id, "decline"
    )

    assert result == "unmet"
    assert demand.status == "unmet"
    assert athar_pass.status == "pending_recovery"
    assert offer.reserved_capacity == 0


def test_wrong_business(scenario):

    source, artisan, other, offer = scenario

    demand, athar_pass = create_demand(
        source.id, offer.id, 2, True
    )

    with pytest.raises(ReservationError):

        process_reservation(
            demand.id, other.id, "confirm"
        )

    assert demand.status == "requested"
    assert offer.reserved_capacity == 0


def test_ahmed_unmet_demand(scenario):

    source, artisan, other, offer = scenario

    demand, athar_pass = create_demand(
        source.id, offer.id, 4, True
    )

    assert demand.status == "unmet"
    assert athar_pass.status == "pending_recovery"
    assert demand.quantity == 4
    assert demand.potential_value_fils == 30000

    with pytest.raises(ReservationError):

        process_reservation(
            demand.id, artisan.id, "confirm"
        )

    assert offer.reserved_capacity == 0


# ==========================================
# HTTP INTEGRATION AND AUTHORIZATION TESTS
# ==========================================

import json
import re
from pathlib import Path

from flask import current_app, g
from flask_wtf.csrf import CSRFProtect
from app.routes import main


@pytest.fixture
def http_client(scenario, monkeypatch):

    source, artisan, other, offer = scenario

    app = current_app._get_current_object()

    app.config.update(
        TESTING=True,
        SECRET_KEY="isolated-http-test-key"
    )

    app.template_folder = str(
        Path(__file__).resolve().parents[1]
        / "app" / "templates"
    )

    # The test fixture retains an application context.
    # Reset request-local CSRF cache between HTTP requests.

    @app.before_request
    def reset_test_csrf_cache():
        g.pop("csrf_token", None)
        g.pop("csrf_valid", None)

    CSRFProtect(app)

    app.config["ATHAR_LEGACY_DEMO"] = True
    app.register_blueprint(main)

    monkeypatch.setenv(
        "ATHAR_DEMO_BUSINESS_PASSWORDS",
        json.dumps({
            str(artisan.id): "test-password"
        })
    )

    return app.test_client()


def csrf_from(response):

    match = re.search(
        r'name="csrf_token"\s+value="([^"]+)"',
        response.get_data(as_text=True)
    )

    assert match is not None

    return match.group(1)


def login_business(client, business_id):

    page = client.get(
        f"/business/dashboard?business_id={business_id}"
    )

    response = client.post(
        "/business/login",
        data={
            "business_id": business_id,
            "password": "test-password",
            "csrf_token": csrf_from(page)
        },
        follow_redirects=True
    )

    assert response.status_code == 200, response.get_data(as_text=True)

    assert b"Business management enabled" in response.data

    return response


def test_http_business_dashboard(
    scenario, http_client
):

    source, artisan, other, offer = scenario

    response = http_client.get(
        f"/business/dashboard?business_id={artisan.id}"
    )

    assert response.status_code == 200, response.get_data(as_text=True)

    assert b"Business management access" in response.data


def test_http_unauthorized_confirmation(
    scenario, http_client
):

    source, artisan, other, offer = scenario

    demand, athar_pass = create_demand(
        source.id, offer.id, 2, True
    )

    page = http_client.get(
        f"/business/dashboard?business_id={artisan.id}"
    )

    response = http_client.post(
        f"/business/reservation/{demand.id}",
        data={
            "action": "confirm",
            "csrf_token": csrf_from(page)
        }
    )

    assert response.status_code == 403
    assert demand.status == "requested"
    assert offer.reserved_capacity == 0


def test_http_missing_csrf(
    scenario, http_client
):

    source, artisan, other, offer = scenario

    demand, athar_pass = create_demand(
        source.id, offer.id, 2, True
    )

    login_business(http_client, artisan.id)

    response = http_client.post(
        f"/business/reservation/{demand.id}",
        data={"action": "confirm"}
    )

    assert response.status_code == 400
    assert offer.reserved_capacity == 0


def test_http_visitor_confirmation(
    scenario, http_client
):

    source, artisan, other, offer = scenario

    page = http_client.get(
        f"/offers/{offer.id}?source={source.id}"
    )

    response = http_client.post(
        "/demand",
        data={
            "offer_id": offer.id,
            "source_festival_id": source.id,
            "quantity": 2,
            "consent": "yes",
            "csrf_token": csrf_from(page)
        }
    )

    assert response.status_code == 302

    pass_url = response.headers["Location"]

    demand = offer.demand_requests[0]

    dashboard = login_business(
        http_client, artisan.id
    )

    response = http_client.post(
        f"/business/reservation/{demand.id}",
        data={
            "action": "confirm",
            "csrf_token": csrf_from(dashboard)
        },
        follow_redirects=True
    )

    assert response.status_code == 200, response.get_data(as_text=True)
    assert offer.reserved_capacity == 2

    visitor_pass = http_client.get(pass_url)

    assert visitor_pass.status_code == 200

    assert b"Your reservation is confirmed." in visitor_pass.data


def test_http_ahmed_recovery(
    scenario, http_client
):

    source, artisan, other, offer = scenario

    page = http_client.get(
        f"/offers/{offer.id}?source={source.id}"
    )

    response = http_client.post(
        "/demand",
        data={
            "offer_id": offer.id,
            "source_festival_id": source.id,
            "quantity": 4,
            "consent": "yes",
            "csrf_token": csrf_from(page)
        },
        follow_redirects=True
    )

    assert response.status_code == 200, response.get_data(as_text=True)

    assert b"Your journey does not end here." in response.data

    assert b"PENDING RECOVERY" in response.data

    assert offer.reserved_capacity == 0

    assert offer.demand_requests[0].status == "unmet"


def test_http_remote_business_login_blocked(
    scenario, http_client
):

    source, artisan, other, offer = scenario

    page = http_client.get(
        f"/business/dashboard?business_id={artisan.id}"
    )

    response = http_client.post(
        "/business/login",
        data={
            "business_id": artisan.id,
            "password": "test-password",
            "csrf_token": csrf_from(page)
        },
        environ_overrides={
            "REMOTE_ADDR": "192.0.2.10"
        }
    )

    assert response.status_code == 403


# ==========================================
# ATHAR RECOVERY MATCHING TESTS
# ==========================================

from app.services.recovery_service import (
    find_recovery_options
)


@pytest.fixture
def recovery_scenario(scenario):

    source, artisan, other, original = scenario

    alternatives = []

    for name, price, capacity in [
        ("Affordable Alternative", 7500, 6),
        ("Premium Alternative", 8500, 8),
        ("Limited Capacity", 7000, 3)
    ]:

        business = Business(
            name=name,
            community_id=artisan.community_id,
            is_demo=True
        )

        db.session.add(business)
        db.session.flush()

        offer = Offer(
            title=original.title,
            category=original.category,
            festival_id=original.festival_id,
            business_id=business.id,
            price_fils=price,
            total_capacity=capacity,
            reserved_capacity=0,
            active=True,
            is_demo=True
        )

        db.session.add(offer)
        alternatives.append(offer)

    db.session.commit()

    return source, original, alternatives


def test_recovery_ranking(recovery_scenario):

    source, original, alternatives = recovery_scenario

    demand, athar_pass = create_demand(
        source.id, original.id, 4, True
    )

    options = find_recovery_options(demand)

    assert len(options) == 2
    assert options[0]["offer_id"] == alternatives[0].id
    assert options[0]["recommended"] is True
    assert options[0]["total_price_fils"] == 30000
    assert options[1]["price_difference_fils"] == 4000

    assert demand.status == "unmet"
    assert all(
        offer.reserved_capacity == 0
        for offer in alternatives
    )


def test_recovery_dynamic_group_size(recovery_scenario):

    source, original, alternatives = recovery_scenario

    demand, athar_pass = create_demand(
        source.id, original.id, 3, True
    )

    options = find_recovery_options(demand)

    assert len(options) == 3
    assert options[0]["offer_id"] == alternatives[2].id
    assert options[0]["total_price_fils"] == 21000


def test_recovery_inactive_offer(recovery_scenario):

    source, original, alternatives = recovery_scenario

    alternatives[0].active = False
    db.session.commit()

    demand, athar_pass = create_demand(
        source.id, original.id, 4, True
    )

    options = find_recovery_options(demand)

    assert len(options) == 1
    assert options[0]["offer_id"] == alternatives[1].id


def test_recovery_incompatible_experience(recovery_scenario):

    source, original, alternatives = recovery_scenario

    alternatives[0].title = "Unrelated Heritage Experience"
    db.session.commit()

    demand, athar_pass = create_demand(
        source.id, original.id, 4, True
    )

    options = find_recovery_options(demand)

    assert len(options) == 1
    assert options[0]["offer_id"] == alternatives[1].id


def test_recovery_no_available_options(recovery_scenario):

    source, original, alternatives = recovery_scenario

    demand, athar_pass = create_demand(
        source.id, original.id, 10, True
    )

    assert find_recovery_options(demand) == []
    assert demand.status == "unmet"


def test_recovery_not_for_confirmed_requests(recovery_scenario):

    source, original, alternatives = recovery_scenario

    demand, athar_pass = create_demand(
        source.id, original.id, 2, True
    )

    process_reservation(
        demand.id, original.business_id, "confirm"
    )

    assert find_recovery_options(demand) == []


def test_recovery_visitor_interface(
    recovery_scenario, http_client
):

    source, original, alternatives = recovery_scenario

    demand, athar_pass = create_demand(
        source.id, original.id, 4, True
    )

    response = http_client.get(
        f"/pass/{athar_pass.pass_token}"
    )

    assert response.status_code == 200
    assert b"RECOMMENDED MATCH" in response.data
    assert b"Affordable Alternative" in response.data
    assert b"Premium Alternative" in response.data
    assert b"Limited Capacity" not in response.data


from app.models import RecoveryTransfer, AtharPass

from app.services.recovery_transfer_service import (
    accept_recovery,
    RecoveryTransferError
)


def test_recovery_acceptance(recovery_scenario):

    source, original, alternatives = recovery_scenario

    demand, athar_pass = create_demand(
        source.id, original.id, 4, True
    )

    token = accept_recovery(
        athar_pass.pass_token,
        alternatives[0].id,
        30000
    )

    replacement_pass = AtharPass.query.filter_by(
        pass_token=token
    ).one()

    replacement = replacement_pass.demand_request

    assert demand.status == "transferred"
    assert athar_pass.status == "transferred"

    assert replacement.status == "requested"
    assert replacement.quantity == 4
    assert replacement.source_festival_id == source.id
    assert replacement.offer_id == alternatives[0].id

    assert replacement.potential_value_fils == 30000
    assert alternatives[0].reserved_capacity == 0

    transfer = RecoveryTransfer.query.one()

    assert transfer.original_demand_id == demand.id
    assert transfer.replacement_demand_id == replacement.id


def test_recovery_duplicate_transfer(recovery_scenario):

    source, original, alternatives = recovery_scenario

    demand, athar_pass = create_demand(
        source.id, original.id, 4, True
    )

    original_token = athar_pass.pass_token

    accept_recovery(
        original_token, alternatives[0].id, 30000
    )

    with pytest.raises(RecoveryTransferError):

        accept_recovery(
            original_token, alternatives[1].id, 34000
        )

    assert RecoveryTransfer.query.count() == 1


def test_recovery_changed_price(recovery_scenario):

    source, original, alternatives = recovery_scenario

    demand, athar_pass = create_demand(
        source.id, original.id, 4, True
    )

    alternatives[0].price_fils = 8000
    db.session.commit()

    with pytest.raises(RecoveryTransferError):

        accept_recovery(
            athar_pass.pass_token,
            alternatives[0].id,
            30000
        )

    assert demand.status == "unmet"
    assert RecoveryTransfer.query.count() == 0


def test_recovery_changed_capacity(recovery_scenario):

    source, original, alternatives = recovery_scenario

    demand, athar_pass = create_demand(
        source.id, original.id, 4, True
    )

    alternatives[0].reserved_capacity = 4
    db.session.commit()

    with pytest.raises(RecoveryTransferError):

        accept_recovery(
            athar_pass.pass_token,
            alternatives[0].id,
            30000
        )

    assert demand.status == "unmet"
    assert RecoveryTransfer.query.count() == 0


def test_recovery_business_confirmation(
    recovery_scenario
):

    source, original, alternatives = recovery_scenario

    demand, athar_pass = create_demand(
        source.id, original.id, 4, True
    )

    token = accept_recovery(
        athar_pass.pass_token,
        alternatives[0].id,
        30000
    )

    replacement_pass = AtharPass.query.filter_by(
        pass_token=token
    ).one()

    replacement = replacement_pass.demand_request

    result = process_reservation(
        replacement.id,
        alternatives[0].business_id,
        "confirm"
    )

    assert result == "confirmed"
    assert replacement_pass.status == "confirmed"
    assert alternatives[0].reserved_capacity == 4
    assert original.reserved_capacity == 0
    assert demand.status == "transferred"


def test_http_recovery_acceptance(
    recovery_scenario, http_client
):

    source, original, alternatives = recovery_scenario

    demand, athar_pass = create_demand(
        source.id, original.id, 4, True
    )

    old_url = f"/pass/{athar_pass.pass_token}"

    page = http_client.get(old_url)

    response = http_client.post(
        old_url + "/recover",
        data={
            "offer_id": alternatives[0].id,
            "quoted_total_fils": 30000,
            "consent": "yes",
            "csrf_token": csrf_from(page)
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Affordable Alternative" in response.data
    assert b"JOURNEY CONTINUITY" in response.data

    assert demand.status == "transferred"

    old_pass = http_client.get(
        old_url,
        follow_redirects=True
    )

    assert old_pass.status_code == 200
    assert b"Affordable Alternative" in old_pass.data


# ==========================================
# ATHAR COLLABORATIVE FULFILLMENT TESTS
# ==========================================

from app.services.collaboration_service import (
    find_collaboration_plan
)


def test_collaboration_optimal_allocation(recovery_scenario):

    source, original, alternatives = recovery_scenario

    demand, athar_pass = create_demand(
        source.id, original.id, 10, True
    )

    plan = find_collaboration_plan(
        demand, allow_split=True
    )

    assert plan is not None
    assert plan["allocated_quantity"] == 10
    assert plan["business_count"] == 3
    assert plan["original_value_fils"] == 75000
    assert plan["total_value_fils"] == 74500
    assert plan["price_difference_fils"] == -500

    allocation = {
        item["offer_id"]: item["quantity"]
        for item in plan["allocations"]
    }

    assert allocation[alternatives[0].id] == 6
    assert allocation[alternatives[1].id] == 1
    assert allocation[alternatives[2].id] == 3

    assert demand.status == "unmet"

    assert all(
        offer.reserved_capacity == 0
        for offer in alternatives
    )


def test_collaboration_requires_permission(recovery_scenario):

    source, original, alternatives = recovery_scenario

    demand, athar_pass = create_demand(
        source.id, original.id, 10, True
    )

    assert find_collaboration_plan(demand) is None


def test_collaboration_prefers_single_business(recovery_scenario):

    source, original, alternatives = recovery_scenario

    demand, athar_pass = create_demand(
        source.id, original.id, 4, True
    )

    assert find_recovery_options(demand)

    assert find_collaboration_plan(
        demand, allow_split=True
    ) is None


def test_collaboration_insufficient_capacity(recovery_scenario):

    source, original, alternatives = recovery_scenario

    alternatives[1].active = False
    alternatives[2].active = False

    db.session.commit()

    demand, athar_pass = create_demand(
        source.id, original.id, 10, True
    )

    assert find_collaboration_plan(
        demand, allow_split=True
    ) is None


def test_collaboration_no_duplicate_business(recovery_scenario):

    source, original, alternatives = recovery_scenario

    alternatives[1].business_id = alternatives[0].business_id
    alternatives[2].active = False

    db.session.commit()

    demand, athar_pass = create_demand(
        source.id, original.id, 10, True
    )

    # Two offers from the same business must not
    # be treated as independent business capacity.

    assert find_collaboration_plan(
        demand, allow_split=True
    ) is None


def test_collaboration_confirmed_request(recovery_scenario):

    source, original, alternatives = recovery_scenario

    demand, athar_pass = create_demand(
        source.id, original.id, 2, True
    )

    process_reservation(
        demand.id, original.business_id, "confirm"
    )

    assert find_collaboration_plan(
        demand, allow_split=True
    ) is None


def test_http_collaboration_interface(
    recovery_scenario, http_client
):

    source, original, alternatives = recovery_scenario

    demand, athar_pass = create_demand(
        source.id, original.id, 10, True
    )

    url = f"/pass/{athar_pass.pass_token}"

    page = http_client.get(url)

    assert page.status_code == 200
    assert b"Explore Collaborative Options" in page.data
    assert b"Proposed collaborative arrangement" not in page.data

    response = http_client.get(
        url + "?allow_split=yes"
    )

    assert response.status_code == 200
    assert b"Proposed collaborative arrangement" in response.data
    assert b"AED 745.00" in response.data
    assert b"Keep My Group Together" in response.data

    assert demand.status == "unmet"
    assert all(
        offer.reserved_capacity == 0
        for offer in alternatives
    )


def test_http_collaboration_hidden_for_single_match(
    recovery_scenario, http_client
):

    source, original, alternatives = recovery_scenario

    demand, athar_pass = create_demand(
        source.id, original.id, 4, True
    )

    response = http_client.get(
        f"/pass/{athar_pass.pass_token}?allow_split=yes"
    )

    assert response.status_code == 200
    assert b"RECOMMENDED MATCH" in response.data
    assert b"Proposed collaborative arrangement" not in response.data


from datetime import datetime, timedelta, timezone

from app.models import Transaction

from app.services.redemption_service import (
    redeem_pass,
    RedemptionError
)


def test_pass_redemption(scenario):

    source, artisan, other, offer = scenario

    demand, athar_pass = create_demand(
        source.id, offer.id, 2, True
    )

    process_reservation(
        demand.id, artisan.id, "confirm"
    )

    transaction = redeem_pass(
        athar_pass.pass_token, artisan.id
    )

    assert demand.status == "redeemed"
    assert athar_pass.status == "redeemed"
    assert athar_pass.redeemed_at is not None
    assert transaction.amount_fils == 15000
    assert transaction.verification_status == "simulated"
    assert offer.reserved_capacity == 2
    assert Transaction.query.count() == 1


def test_duplicate_redemption(scenario):

    source, artisan, other, offer = scenario

    demand, athar_pass = create_demand(
        source.id, offer.id, 2, True
    )

    process_reservation(
        demand.id, artisan.id, "confirm"
    )

    redeem_pass(
        athar_pass.pass_token, artisan.id
    )

    with pytest.raises(RedemptionError):

        redeem_pass(
            athar_pass.pass_token, artisan.id
        )

    assert Transaction.query.count() == 1


def test_wrong_business_redemption(scenario):

    source, artisan, other, offer = scenario

    demand, athar_pass = create_demand(
        source.id, offer.id, 2, True
    )

    process_reservation(
        demand.id, artisan.id, "confirm"
    )

    with pytest.raises(RedemptionError):

        redeem_pass(
            athar_pass.pass_token, other.id
        )

    assert demand.status == "confirmed"
    assert Transaction.query.count() == 0


def test_unconfirmed_redemption(scenario):

    source, artisan, other, offer = scenario

    demand, athar_pass = create_demand(
        source.id, offer.id, 2, True
    )

    with pytest.raises(RedemptionError):

        redeem_pass(
            athar_pass.pass_token, artisan.id
        )

    assert demand.status == "requested"
    assert Transaction.query.count() == 0


def test_expired_pass_redemption(scenario):

    source, artisan, other, offer = scenario

    demand, athar_pass = create_demand(
        source.id, offer.id, 2, True
    )

    process_reservation(
        demand.id, artisan.id, "confirm"
    )

    athar_pass.expires_at = (
        datetime.now(timezone.utc) - timedelta(days=1)
    )

    db.session.commit()

    with pytest.raises(RedemptionError):

        redeem_pass(
            athar_pass.pass_token, artisan.id
        )

    assert demand.status == "confirmed"
    assert Transaction.query.count() == 0


def test_http_qr_redemption(scenario, http_client):

    source, artisan, other, offer = scenario

    demand, athar_pass = create_demand(
        source.id, offer.id, 2, True
    )

    url = f"/pass/{athar_pass.pass_token}"

    assert http_client.get(url + "/qr").status_code == 403

    process_reservation(
        demand.id, artisan.id, "confirm"
    )

    qr = http_client.get(url + "/qr")

    assert qr.status_code == 200
    assert qr.mimetype == "image/png"

    dashboard = login_business(
        http_client, artisan.id
    )

    response = http_client.post(
        "/business/redeem",
        data={
            "pass_token": athar_pass.pass_token,
            "completed": "yes",
            "csrf_token": csrf_from(dashboard)
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert Transaction.query.count() == 1

    page = http_client.get(url)

    assert b"Experience successfully completed" in page.data

    assert http_client.get(url + "/qr").status_code == 403


# ==========================================
# ATHAR REGIONAL ECONOMIC IMPACT TESTS
# ==========================================

from app.models import RecoveryTransfer

from app.services.impact_service import (
    get_regional_impact
)

from app.services.recovery_transfer_service import (
    accept_recovery
)


def impact_transfer(demand, offer):

    from app.models import DemandRequest

    accept_recovery(
        demand.athar_pass.pass_token,
        offer.id,
        demand.quantity * offer.price_fils
    )

    transfer = RecoveryTransfer.query.filter_by(
        original_demand_id=demand.id
    ).one()

    return db.session.get(
        DemandRequest,
        transfer.replacement_demand_id
    )


def test_impact_lifecycle(scenario):

    source, artisan, other, offer = scenario

    demand, athar_pass = create_demand(
        source.id, offer.id, 2, True
    )

    metrics = get_regional_impact()["metrics"]

    assert metrics["unique_opportunities"] == 1
    assert metrics["pending_value_fils"] == 15000
    assert metrics["completed_value_fils"] == 0

    process_reservation(
        demand.id, artisan.id, "confirm"
    )

    metrics = get_regional_impact()["metrics"]

    assert metrics["pending_requests"] == 0
    assert metrics["confirmed_value_fils"] == 15000
    assert metrics["completed_value_fils"] == 0

    redeem_pass(
        athar_pass.pass_token, artisan.id
    )

    metrics = get_regional_impact()["metrics"]

    assert metrics["unique_opportunities"] == 1
    assert metrics["confirmed_requests"] == 0
    assert metrics["completed_experiences"] == 1
    assert metrics["completed_value_fils"] == 15000
    assert metrics["participants_served"] == 2


def test_impact_recovery_deduplication(recovery_scenario):

    source, original, alternatives = recovery_scenario

    demand, athar_pass = create_demand(
        source.id, original.id, 4, True
    )

    replacement = impact_transfer(
        demand, alternatives[1]
    )

    process_reservation(
        replacement.id,
        replacement.offer.business_id,
        "confirm"
    )

    redeem_pass(
        replacement.athar_pass.pass_token,
        replacement.offer.business_id
    )

    result = get_regional_impact()

    metrics = result["metrics"]

    assert metrics["total_demand_records"] == 2
    assert metrics["unique_opportunities"] == 1
    assert metrics["recovery_transfers"] == 1
    assert metrics["recovered_completed"] == 1
    assert metrics["recovered_original_value_fils"] == 30000
    assert metrics["completed_value_fils"] == 34000
    assert metrics["recovered_completed_value_fils"] == 34000
    assert metrics["excluded_records"] == 0
    assert len(result["journeys"]) == 1
    assert len(result["flows"]) == 1
    assert result["flows"][0]["value_fils"] == 34000
    assert result["flows"][0]["participants"] == 4
    assert result["flows"][0]["recovered_experiences"] == 1
    assert result["flows"][0]["recovered_value_fils"] == 34000


def test_impact_multiple_transfers(recovery_scenario):

    source, original, alternatives = recovery_scenario

    demand, athar_pass = create_demand(
        source.id, original.id, 4, True
    )

    first = impact_transfer(
        demand, alternatives[0]
    )

    process_reservation(
        first.id,
        first.offer.business_id,
        "decline"
    )

    second = impact_transfer(
        first, alternatives[1]
    )

    process_reservation(
        second.id,
        second.offer.business_id,
        "confirm"
    )

    redeem_pass(
        second.athar_pass.pass_token,
        second.offer.business_id
    )

    result = get_regional_impact()
    metrics = result["metrics"]

    assert metrics["total_demand_records"] == 3
    assert metrics["unique_opportunities"] == 1
    assert metrics["recovery_transfers"] == 2
    assert metrics["recovery_journeys"] == 1
    assert metrics["completed_experiences"] == 1
    assert metrics["completed_value_fils"] == 34000
    assert metrics["participants_served"] == 4
    assert metrics["excluded_records"] == 0
    assert len(result["journeys"]) == 1
    assert result["journeys"][0]["transfer_count"] == 2


def test_impact_invalid_transaction(scenario):

    source, artisan, other, offer = scenario

    demand, athar_pass = create_demand(
        source.id, offer.id, 2, True
    )

    process_reservation(
        demand.id, artisan.id, "confirm"
    )

    transaction = redeem_pass(
        athar_pass.pass_token, artisan.id
    )

    transaction.verification_status = "pending"
    db.session.commit()

    metrics = get_regional_impact()["metrics"]

    assert metrics["completed_experiences"] == 0
    assert metrics["completed_value_fils"] == 0
    assert metrics["excluded_records"] == 1

    transaction.verification_status = "simulated"
    transaction.amount_fils = 999999

    db.session.commit()

    metrics = get_regional_impact()["metrics"]

    assert metrics["completed_value_fils"] == 0
    assert metrics["excluded_records"] == 1


def test_impact_incomplete_transfer(scenario):

    source, artisan, other, offer = scenario

    demand, athar_pass = create_demand(
        source.id, offer.id, 2, True
    )

    # Simulate inconsistent data:
    # transferred request without a replacement.

    demand.status = "transferred"

    db.session.commit()

    metrics = get_regional_impact()["metrics"]

    assert metrics["unique_opportunities"] == 0
    assert metrics["completed_value_fils"] == 0
    assert metrics["excluded_records"] == 1


def test_http_regional_impact(
    recovery_scenario, http_client
):

    source, original, alternatives = recovery_scenario

    demand, athar_pass = create_demand(
        source.id, original.id, 4, True
    )

    replacement = impact_transfer(
        demand, alternatives[1]
    )

    process_reservation(
        replacement.id,
        replacement.offer.business_id,
        "confirm"
    )

    redeem_pass(
        replacement.athar_pass.pass_token,
        replacement.offer.business_id
    )

    response = http_client.get("/insights")

    assert response.status_code == 200
    assert b"Regional Economic Intelligence" in response.data
    assert b"AED 340.00" in response.data
    assert b"AED 300.00" in response.data

    # Private redemption credentials must not appear
    # on the public intelligence dashboard.

    assert replacement.athar_pass.pass_token.encode() not in response.data


from app.models import DiscoveryInterest

from app.services.discovery_service import (
    register_interest,
    get_emerging_opportunities,
    matching_offers,
    DiscoveryError
)


def discovery_test_interest(scenario, key, quantity=4):

    source, artisan, other, offer = scenario

    return register_interest(
        source_festival_id=source.id,
        community_id=artisan.community_id,
        experience_key="pottery",
        quantity=quantity,
        budget_aed="80",
        consent_given=True,
        visitor_key=key
    )


def test_discovery_registration(scenario):

    interest = discovery_test_interest(
        scenario, "test-visitor-key-001"
    )

    assert interest.potential_value_fils == 32000

    assert DiscoveryInterest.query.count() == 1

    # Discovery must not inflate reservation impact.

    assert get_regional_impact()["metrics"][
        "unique_opportunities"
    ] == 0


def test_discovery_duplicate_interest(scenario):

    discovery_test_interest(
        scenario, "test-visitor-key-001"
    )

    with pytest.raises(DiscoveryError):

        discovery_test_interest(
            scenario, "test-visitor-key-001"
        )

    assert DiscoveryInterest.query.count() == 1


def test_discovery_requires_consent(scenario):

    source, artisan, other, offer = scenario

    with pytest.raises(DiscoveryError):

        register_interest(
            source.id,
            artisan.community_id,
            "pottery",
            4,
            "80",
            False,
            "test-visitor-key-001"
        )

    assert DiscoveryInterest.query.count() == 0


def test_discovery_existing_offer(scenario):

    source, artisan, other, offer = scenario

    offer.title = "Traditional Pottery Making Workshop"

    db.session.commit()

    assert matching_offers(
        "pottery", artisan.community_id
    )

    with pytest.raises(DiscoveryError):

        discovery_test_interest(
            scenario, "test-visitor-key-001"
        )


def test_discovery_aggregation(scenario):

    for i, quantity in enumerate([4, 5, 8, 10]):

        discovery_test_interest(
            scenario,
            f"test-visitor-key-{i:03d}",
            quantity
        )

    opportunities = get_emerging_opportunities()

    assert len(opportunities) == 1

    item = opportunities[0]

    assert item["interest_count"] == 4
    assert item["participants"] == 27
    assert item["potential_value_fils"] == 216000
    assert item["signal"] == "Emerging demand"


def test_http_discovery(scenario, http_client):

    source, artisan, other, offer = scenario

    url = (
        f"/discover?source={source.id}"
        f"&community={artisan.community_id}"
        "&experience=pottery"
    )

    page = http_client.get(url)

    assert page.status_code == 200

    assert b"Register My Interest" in page.data

    response = http_client.post(
        "/discover",
        data={
            "csrf_token": csrf_from(page),
            "source": source.id,
            "community": artisan.community_id,
            "experience": "pottery",
            "quantity": 4,
            "budget": "80",
            "consent": "yes"
        },
        follow_redirects=True
    )

    assert response.status_code == 200

    assert DiscoveryInterest.query.count() == 1

    assert b"AED 320.00" in response.data

    assert b"Early interest" in response.data


# ==========================================
# ATHAR INTELLIGENCE REGRESSION TESTS
# ==========================================

import json

from types import SimpleNamespace

from app.services import intelligence_service


def test_intelligence_context(scenario):

    source, artisan, other, offer = scenario

    demand, athar_pass = create_demand(
        source.id, offer.id, 2, True
    )

    process_reservation(
        demand.id, artisan.id, "confirm"
    )

    redeem_pass(
        athar_pass.pass_token, artisan.id
    )

    context = (
        intelligence_service.build_intelligence_context()
    )

    assert context["exchange"]["unique_opportunities"] == 1
    assert context["impact"]["completed_value_aed"] == 150
    assert context["impact"]["participants_served"] == 2

    serialized = json.dumps(context)

    assert athar_pass.pass_token not in serialized
    assert "visitor_key" not in serialized
    assert "pass_token" not in serialized
    assert "password" not in serialized


def test_intelligence_without_api_key(
    scenario, monkeypatch
):

    monkeypatch.delenv(
        "OPENAI_API_KEY", raising=False
    )

    result = (
        intelligence_service.generate_intelligence_brief()
    )

    assert result["mode"] == "database_only"
    assert "context" in result
    assert result["analysis"]


def test_intelligence_provider_integration(
    scenario, monkeypatch
):

    import openai

    captured = {}

    def fake_create(**kwargs):

        captured.update(kwargs)

        return SimpleNamespace(
            output_text=json.dumps({
                "summary": "Simulated AI test report.",
                "suggestions": [
                    {
                        "title": "Review customer requests",
                        "category": "exchange",
                        "priority": "medium",
                        "why": "Customer requests need review.",
                        "action": "Check available local providers."
                    }
                ]
            })
        )

    fake_client = SimpleNamespace(
        responses=SimpleNamespace(
            create=fake_create
        )
    )

    monkeypatch.setenv(
        "OPENAI_API_KEY", "test-key-only"
    )

    monkeypatch.setenv(
        "ATHAR_AI_MODEL", "test-model"
    )

    monkeypatch.setattr(
        openai,
        "OpenAI",
        lambda **kwargs: fake_client
    )

    result = (
        intelligence_service.generate_intelligence_brief()
    )

    assert result["mode"] == "ai_generated"
    assert result["analysis"] == "Simulated AI test report."
    assert captured["model"] == "test-model"
    assert captured["store"] is False

    payload = json.loads(captured["input"])

    assert "exchange" in payload
    assert "recover" in payload
    assert "discover" in payload
    assert "impact" in payload
    assert "test-key-only" not in captured["input"]


def test_http_intelligence_generation(
    scenario, http_client, monkeypatch
):

    monkeypatch.setenv(
        "OPENAI_API_KEY", "test-key-only"
    )

    calls = []

    def fake_report():

        calls.append(1)

        return {
            "mode": "ai_generated",
            "analysis": "Test regional intelligence report.",
            "context":
                intelligence_service.build_intelligence_context()
        }

    monkeypatch.setattr(
        intelligence_service,
        "generate_intelligence_brief",
        fake_report
    )

    page = http_client.get("/intelligence")

    assert page.status_code == 200
    assert len(calls) == 0

    response = http_client.post(
        "/intelligence",
        data={"csrf_token": csrf_from(page)},
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Test regional intelligence report." in response.data
    assert len(calls) == 1

    refreshed = http_client.get("/intelligence")

    assert refreshed.status_code == 200
    assert len(calls) == 1

    # Immediate regeneration must be rate-limited.

    response = http_client.post(
        "/intelligence",
        data={"csrf_token": csrf_from(refreshed)},
        follow_redirects=True
    )

    assert response.status_code == 200
    assert len(calls) == 1


def test_http_intelligence_provider_failure(
    scenario, http_client, monkeypatch
):

    monkeypatch.setenv(
        "OPENAI_API_KEY", "test-key-only"
    )

    def fake_failure():

        raise RuntimeError(
            "PRIVATE_TEST_ERROR_DETAILS"
        )

    monkeypatch.setattr(
        intelligence_service,
        "generate_intelligence_brief",
        fake_failure
    )

    page = http_client.get("/intelligence")

    response = http_client.post(
        "/intelligence",
        data={"csrf_token": csrf_from(page)},
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"temporarily unavailable" in response.data
    assert b"PRIVATE_TEST_ERROR_DETAILS" not in response.data


def test_http_intelligence_remote_access(
    scenario, http_client
):

    response = http_client.get(
        "/intelligence",
        environ_overrides={
            "REMOTE_ADDR": "203.0.113.10"
        }
    )

    assert response.status_code == 403


def test_http_intelligence_missing_csrf(
    scenario, http_client
):

    response = http_client.post(
        "/intelligence",
        data={}
    )

    assert response.status_code == 400


# Guided experience regression tests (local demo only).
def test_guided_origin_and_session_isolation(scenario, http_client):
    source, artisan, other, offer = scenario
    assert http_client.get(f"/welcome/{source.id}").status_code == 200
    page = http_client.get(f"/offers/{offer.id}")
    assert page.status_code == 200
    assert re.search(r'<option value="' + str(source.id) + r'"\s+selected', page.get_data(as_text=True))
    with http_client.session_transaction() as state:
        assert state["visitor_source_id"] == source.id
    response = http_client.post("/demand", data={
        "offer_id": offer.id, "source_festival_id": source.id,
        "quantity": 2, "consent": "yes", "csrf_token": csrf_from(page)
    })
    assert response.status_code == 302
    journey = http_client.get("/journey")
    assert b"Track reservation" in journey.data
    assert b"Traditional Sadu Weaving Workshop" in journey.data
    separate = current_app.test_client()
    assert b"Your journey is waiting" in separate.get("/journey").data
    login_business(http_client, artisan.id)
    assert b"Track reservation" in http_client.get("/journey").data
    assert b"Business management enabled" in http_client.get("/business/dashboard").data


def test_guided_recovery_one_current_pass(recovery_scenario, http_client):
    source, original, alternatives = recovery_scenario
    demand, original_pass = create_demand(source.id, original.id, 4, True)
    old_url = f"/pass/{original_pass.pass_token}"
    page = http_client.get(old_url)
    response = http_client.post(old_url + "/recover", data={
        "offer_id": alternatives[0].id, "quoted_total_fils": 30000,
        "consent": "yes", "csrf_token": csrf_from(page)
    }, follow_redirects=True)
    assert response.status_code == 200
    journey = http_client.get("/journey").get_data(as_text=True)
    assert journey.count('class="step-card guided-journey-card"') == 1
    assert "Affordable Alternative" in journey
    assert old_url not in journey


def test_guided_direct_redemption(scenario, http_client):
    source, artisan, other, offer = scenario
    demand, athar_pass = create_demand(source.id, offer.id, 2, True)
    process_reservation(demand.id, artisan.id, "confirm")
    dashboard = login_business(http_client, artisan.id)
    assert b"Complete experience" in dashboard.data
    data = {"demand_id": demand.id, "completed": "yes", "csrf_token": csrf_from(dashboard)}
    response = http_client.post("/business/redeem", data=data, follow_redirects=True)
    assert response.status_code == 200
    assert b"Experience completed successfully" in response.data
    assert Transaction.query.count() == 1
    http_client.post("/business/redeem", data=data, follow_redirects=True)
    assert Transaction.query.count() == 1


def test_guided_stale_form_is_rejected(scenario, http_client):
    source, artisan, other, offer = scenario
    demand, athar_pass = create_demand(source.id, offer.id, 2, True)
    page = http_client.get(f"/business/dashboard?business_id={artisan.id}")
    stale = csrf_from(page)
    login_business(http_client, artisan.id)
    response = http_client.post(f"/business/reservation/{demand.id}", data={"action":"confirm", "csrf_token":stale})
    assert response.status_code == 400
    assert b"This form needs a refresh" in response.data
    assert demand.status == "requested"


def test_guided_direct_redemption_wrong_business(scenario, http_client, monkeypatch):
    source, artisan, other, offer = scenario
    demand, athar_pass = create_demand(source.id, offer.id, 2, True)
    process_reservation(demand.id, artisan.id, "confirm")
    monkeypatch.setenv("ATHAR_DEMO_BUSINESS_PASSWORDS", json.dumps({str(other.id): "test-password"}))
    dashboard = login_business(http_client, other.id)
    response = http_client.post("/business/redeem", data={
        "demand_id": demand.id, "completed": "yes", "csrf_token": csrf_from(dashboard)
    })
    assert response.status_code == 403
    assert Transaction.query.count() == 0
    assert demand.status == "confirmed"


# Regional map and receipt regression tests.
def test_regional_map_uses_demo_listings_and_preserves_origin(scenario, http_client):
    source, artisan, other, offer = scenario
    from app.services.regional_map_service import build_regional_map
    extra = Community(name="Ghayathi")
    unknown = Community(name="Unmapped test community")
    db.session.add_all([extra, unknown])
    db.session.commit()
    data = {item["name"]: item for item in build_regional_map(source)}
    assert data["Liwa"]["is_origin"]
    assert data["Madinat Zayed"]["offer_count"] == 1
    assert data["Ghayathi"]["point"] is not None
    assert data["Ghayathi"]["offer_count"] == 0
    assert data["Unmapped test community"]["point"] is None
    http_client.get(f"/welcome/{source.id}")
    response = http_client.get("/map")
    assert response.status_code == 200
    assert b"YOUR STARTING COMMUNITY" in response.data
    assert b"Unmapped test community" in response.data
    assert f'/festivals/{offer.festival_id}'.encode() in response.data
    with http_client.session_transaction() as state:
        assert state["visitor_source_id"] == source.id


def test_impact_receipt_requires_completed_pass(scenario, http_client):
    source, artisan, other, offer = scenario
    demand, athar_pass = create_demand(source.id, offer.id, 2, True)
    url = f"/pass/{athar_pass.pass_token}/receipt"
    assert http_client.get(url).status_code == 404
    process_reservation(demand.id, artisan.id, "confirm")
    assert http_client.get(url).status_code == 404
    assert http_client.get("/pass/not-a-real-token/receipt").status_code == 404
    assert Transaction.query.count() == 0


def test_impact_receipt_completed_read_only(scenario, http_client):
    source, artisan, other, offer = scenario
    demand, athar_pass = create_demand(source.id, offer.id, 2, True)
    process_reservation(demand.id, artisan.id, "confirm")
    transaction = redeem_pass(athar_pass.pass_token, artisan.id)
    url = f"/pass/{athar_pass.pass_token}/receipt"
    response = http_client.get(url)
    assert response.status_code == 200
    assert b"AED 150.00" in response.data
    assert b"Demo Sadu Artisan" in response.data
    assert b"not a payment receipt or tax invoice" in response.data
    assert f"ATH-IMPACT-{transaction.id:06d}".encode() in response.data
    assert athar_pass.pass_token.encode() not in response.data
    assert response.headers["Cache-Control"] == "no-store"
    assert response.headers["Referrer-Policy"] == "no-referrer"
    assert http_client.get(url).status_code == 200
    assert Transaction.query.count() == 1
    assert b"View digital impact receipt" in http_client.get("/journey").data


def test_impact_receipt_recovery_uses_final_value(recovery_scenario, http_client):
    source, original, alternatives = recovery_scenario
    demand, old_pass = create_demand(source.id, original.id, 4, True)
    old_token = old_pass.pass_token
    premium = alternatives[1]
    token = accept_recovery(old_token, premium.id, 34000)
    active = AtharPass.query.filter_by(pass_token=token).one()
    process_reservation(active.demand_request_id, premium.business_id, "confirm")
    redeem_pass(token, premium.business_id)
    response = http_client.get(f"/pass/{old_token}/receipt", follow_redirects=True)
    assert response.status_code == 200
    assert b"Opportunity recovered" in response.data
    assert b"AED 300.00" in response.data
    assert b"AED 340.00" in response.data
    assert b"1 completed journey" in response.data
    assert Transaction.query.count() == 1


def test_impact_receipt_rejects_inconsistent_transaction(scenario, http_client):
    source, artisan, other, offer = scenario
    demand, athar_pass = create_demand(source.id, offer.id, 2, True)
    process_reservation(demand.id, artisan.id, "confirm")
    transaction = redeem_pass(athar_pass.pass_token, artisan.id)
    transaction.amount_fils += 1
    db.session.commit()
    assert http_client.get(f"/pass/{athar_pass.pass_token}/receipt").status_code == 404


# Opportunity Lab: actual matching logic, hypothetical input, no writes.
from app.models import DemandRequest

def test_lab_single_recovery_is_read_only(recovery_scenario, http_client):
    source, original, alternatives = recovery_scenario
    response = http_client.get('/business/opportunity-lab', query_string={
        'run': '1', 'source': source.id, 'offer': original.id, 'quantity': '4', 'split': 'yes'
    })
    assert response.status_code == 200
    assert b'Ranked alternatives' in response.data
    assert b'AED 300.00' in response.data
    assert b'AED 340.00' in response.data
    assert b'Collective fulfillment proposal' not in response.data
    assert DemandRequest.query.count() == AtharPass.query.count() == Transaction.query.count() == 0
    assert all(item.reserved_capacity == 0 for item in alternatives)


def test_lab_collective_proposal_requires_split(recovery_scenario, http_client):
    source, original, alternatives = recovery_scenario
    params = {'run': '1', 'source': source.id, 'offer': original.id, 'quantity': '10'}
    response = http_client.get('/business/opportunity-lab', query_string=params)
    assert b'No full match' in response.data
    params['split'] = 'yes'
    response = http_client.get('/business/opportunity-lab', query_string=params)
    assert response.status_code == 200
    assert b'Collective fulfillment proposal' in response.data
    assert b'AED 745.00' in response.data
    assert b'10 participants across 3 compatible businesses' in response.data
    assert DemandRequest.query.count() == AtharPass.query.count() == Transaction.query.count() == 0
    assert all(item.reserved_capacity == 0 for item in alternatives)


def test_lab_uses_current_capacity(recovery_scenario, http_client):
    source, original, alternatives = recovery_scenario
    for item in alternatives:
        item.reserved_capacity = item.total_capacity
    db.session.commit()
    response = http_client.get('/business/opportunity-lab', query_string={
        'run': '1', 'source': source.id, 'offer': original.id, 'quantity': '4', 'split': 'yes'
    })
    assert response.status_code == 200
    assert b'No full match' in response.data
    assert DemandRequest.query.count() == 0


def test_lab_rejects_invalid_inputs(scenario, http_client):
    source, artisan, other, offer = scenario
    params = {'run': '1', 'source': source.id, 'offer': offer.id, 'quantity': '100'}
    assert http_client.get('/business/opportunity-lab', query_string=params).status_code == 400
    params.update(quantity='4', source=offer.festival_id)
    assert http_client.get('/business/opportunity-lab', query_string=params).status_code == 400
    params.update(source=source.id, offer=99999)
    assert http_client.get('/business/opportunity-lab', query_string=params).status_code == 400
    assert DemandRequest.query.count() == 0


def test_lab_local_only(scenario, http_client):
    assert http_client.get('/business/opportunity-lab', environ_overrides={'REMOTE_ADDR': '192.0.2.1'}).status_code == 403
    assert http_client.get('/business/opportunity-lab').status_code == 200


def test_flow_bars_use_completed_records(scenario, http_client):
    source, artisan, other, offer = scenario
    demand, athar_pass = create_demand(source.id, offer.id, 2, True)
    response = http_client.get('/insights')
    assert b'No completed economic flows recorded yet.' in response.data
    process_reservation(demand.id, artisan.id, 'confirm')
    redeem_pass(athar_pass.pass_token, artisan.id)
    response = http_client.get('/insights')
    assert response.status_code == 200
    assert b'class="lab-flow-track"' in response.data
    assert b'width: 100.0%' in response.data
    assert b'AED 150.00' in response.data
    assert b'<strong>Direct:</strong> 1 journey' in response.data
    assert b'<strong>Recovered:</strong> 0 journeys' in response.data


# Phase 20: evidence-driven action board
from app.services.action_board_service import build_action_board


def action_board():
    return build_action_board(intelligence_service.build_intelligence_context())


def test_action_board_empty_and_no_api(scenario, http_client, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    assert action_board()["actions"] == []
    page = http_client.get("/intelligence")
    assert page.status_code == 200
    assert b"What should we do next?" in page.data
    assert b"No eligible requests or recorded customer interests" in page.data


def test_action_board_live_match_and_read_only(recovery_scenario, http_client):
    source, original, alternatives = recovery_scenario
    demand, athar_pass = create_demand(source.id, original.id, 4, True)
    assert demand.status == "unmet"
    board = action_board()
    assert board["eligible_recovery"] == 1
    item = board["actions"][0]
    assert item["category"] == "Recover"
    assert item["value_fils"] == 30000
    assert item["alternative"]["business"] == "Affordable Alternative"
    assert item["alternative"]["price_fils"] == 30000
    assert item["alternative"]["difference_fils"] == 0
    assert "split" not in item["params"]
    assert athar_pass.pass_token not in json.dumps(board)
    page = http_client.get("/intelligence")
    assert page.status_code == 200
    assert b"Alternative found" in page.data
    assert athar_pass.pass_token.encode() not in page.data
    lab = http_client.get("/business/opportunity-lab", query_string=item["params"])
    assert lab.status_code == 200
    assert b"Ranked alternatives" in lab.data
    assert DemandRequest.query.count() == AtharPass.query.count() == 1
    assert RecoveryTransfer.query.count() == Transaction.query.count() == 0
    assert all(offer.reserved_capacity == 0 for offer in alternatives)


def test_action_board_refreshes_after_capacity_changes(recovery_scenario):
    source, original, alternatives = recovery_scenario
    demand, _ = create_demand(source.id, original.id, 4, True)
    assert demand.status == "unmet"
    assert action_board()["actions"][0]["alternative"]["business"] == "Affordable Alternative"
    alternatives[0].reserved_capacity = alternatives[0].total_capacity
    db.session.commit()
    action = action_board()["actions"][0]
    assert action["alternative"]["business"] == "Premium Alternative"
    assert action["alternative"]["difference_fils"] == 4000
    alternatives[1].reserved_capacity = alternatives[1].total_capacity
    db.session.commit()
    action = action_board()["actions"][0]
    assert action["badge"] == "No full match"
    assert action["alternative"] is None
    assert action["priority"] == "medium"


def test_action_board_deduplicates_transferred_and_completed(recovery_scenario):
    source, original, alternatives = recovery_scenario
    demand, _ = create_demand(source.id, original.id, 4, True)
    assert demand.status == "unmet"
    replacement = impact_transfer(demand, alternatives[1])
    board = action_board()
    assert board["eligible_recovery"] == 0
    assert board["eligible_pending"] == 1
    assert len(board["actions"]) == 1
    item = board["actions"][0]
    assert item["params"]["business_id"] == replacement.offer.business_id
    assert item["value_fils"] == 34000
    process_reservation(replacement.id, replacement.offer.business_id, "confirm")
    redeem_pass(replacement.athar_pass.pass_token, replacement.offer.business_id)
    assert action_board()["actions"] == []


def test_action_board_excludes_expired_unconsented_nondemo(scenario):
    source, artisan, other, offer = scenario
    demand, pass1 = create_demand(source.id, offer.id, 1, True)
    pass1.expires_at = datetime.now(timezone.utc) - timedelta(days=1)
    demand2, _ = create_demand(source.id, offer.id, 1, True)
    demand2.consent_given = False
    demand3, _ = create_demand(source.id, offer.id, 1, True)
    demand3.is_demo = False
    db.session.commit()
    assert action_board()["eligible_pending"] == 0
    assert action_board()["actions"] == []


def test_action_board_limits_and_labels_shortlist(scenario):
    source, artisan, other, offer = scenario
    offer.total_capacity = 10
    db.session.commit()
    for quantity in (1, 2, 3, 4):
        create_demand(source.id, offer.id, quantity, True)
    board = action_board()
    assert board["eligible_pending"] == 4
    assert board["omitted_requests"] == 2
    assert [item["count"] for item in board["actions"]] == [4, 3]


def test_action_board_growth_signals_are_not_sales(scenario, http_client):
    from app.services.discovery_service import register_interest
    from app.services.reverse_tourism_service import register_future_interest
    source, artisan, other, offer = scenario
    register_interest(source.id, artisan.community_id, "pottery", "3", "80", True,
                      "private-discovery-key-1")
    register_future_interest(source.id, "dubai", "traditional_crafts", "monthly",
                             "150", True, "private-future-key-123")
    board = action_board()
    assert [item["category"] for item in board["actions"]] == ["Discover", "Reverse tourism"]
    assert [item["value_fils"] for item in board["actions"]] == [24000, 15000]
    assert all(item["priority"] == "low" for item in board["actions"])
    assert "private-" not in json.dumps(board)
    page = http_client.get("/intelligence")
    assert page.status_code == 200
    assert b"Validate interest" in page.data
    assert b"no confirmed orders or recurring revenue" in page.data
    assert Transaction.query.count() == 0

def test_action_board_declined_request_appears_and_inactive_lab_link(scenario):
    source, artisan, other, offer = scenario
    demand, _ = create_demand(source.id, offer.id, 2, True)
    assert action_board()["eligible_pending"] == 1
    process_reservation(demand.id, artisan.id, "decline")
    offer.active = False
    db.session.commit()
    board = action_board()
    assert board["eligible_pending"] == 0
    assert board["eligible_recovery"] == 1
    action = board["actions"][0]
    assert action["endpoint"] == "main.business_dashboard"
    assert action["alternative"] is None
    assert action["badge"] == "No full match"
