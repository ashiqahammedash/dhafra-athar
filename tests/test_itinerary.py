"""Schedule feasibility and recovery integration for the illustrative pilot."""
from pathlib import Path
import pytest

from flask import Flask, current_app
from app import db, csrf
from app.models import Festival, Community, Business, Offer, DemandRequest, RequestItinerary
from app.services.itinerary_service import VisitWindow, evaluate, ItineraryError
from app.services.demand_service import create_demand, DemandValidationError
from app.services.recovery_service import find_recovery_options
from app.services.recovery_transfer_service import accept_recovery, RecoveryTransferError
from app.services.reservation_service import process_reservation
from app.services.collaboration_service import find_collaboration_plan

def window(**overrides):
    args = dict(visit_date="2026-12-18", arrival="10:30", leave_origin="13:00", deadline="17:30")
    args.update(overrides)
    return VisitWindow.parse(args)

@pytest.fixture
def timed_scenario():
    app = Flask(__name__, template_folder=str(Path(__file__).resolve().parents[1] / "app" / "templates"))
    app.config.update(SQLALCHEMY_DATABASE_URI="sqlite:///:memory:",
                      SQLALCHEMY_TRACK_MODIFICATIONS=False, TESTING=True,
                      SECRET_KEY="itinerary-test-only", WTF_CSRF_ENABLED=False)
    db.init_app(app)
    csrf.init_app(app)
    from app.routes import main
    app.config["ATHAR_LEGACY_DEMO"] = True
    app.register_blueprint(main)
    with app.app_context():
        db.create_all()
        liwa = Community(name="Liwa")
        madinat = Community(name="Madinat Zayed")
        source = Festival(name="Liwa International Festival", community=liwa, is_demo=True)
        destination = Festival(name="Al Dhafra Festival", community=madinat, is_demo=True)
        db.session.add_all([liwa, madinat, source, destination])
        offers = []
        for name, price, capacity in [
            ("Athar Heritage Crafts (Demo)", 7500, 30),
            ("Madinat Heritage Weaving Studio (Demo)", 7500, 6),
            ("Al Dhafra Traditional Crafts Studio (Demo)", 8500, 8),
            ("Community Sadu Artisan (Demo)", 7000, 3),
        ]:
            business = Business(name=name, community=madinat, is_demo=True)
            offer = Offer(business=business, festival=destination, title="Traditional Sadu Weaving Workshop",
                          category="Traditional Crafts", price_fils=price,
                          total_capacity=capacity, reserved_capacity=0, active=True, is_demo=True)
            db.session.add_all([business, offer])
            offers.append(offer)
        db.session.commit()
        yield source, offers
        db.session.remove()
        db.drop_all()

def test_arrival_and_departure_must_be_ordered():
    with pytest.raises(ItineraryError):
        window(leave_origin="10:00")

def test_outside_demo_dates_rejected():
    with pytest.raises(ItineraryError):
        window(visit_date="2027-08-01")

def test_simultaneous_festivals_only_reachable_sessions(timed_scenario):
    source, (original, early, fit, late) = timed_scenario
    assert evaluate(source, original, window())["fits"]
    assert evaluate(source, early, window())["label"] == "Time conflict"
    assert evaluate(source, fit, window())["session_label"] == "15:30–16:30"
    assert evaluate(source, late, window())["label"] == "Finishes too late"
    assert evaluate(source, fit, window())["earliest"] == "14:15"

def test_exact_boundary_allowed(timed_scenario):
    source, (_, early, _, _) = timed_scenario
    assert evaluate(source, early, window(leave_origin="12:15"))["fits"]
    assert not evaluate(source, early, window(leave_origin="12:16"))["fits"]

def test_origin_must_be_open(timed_scenario):
    source, (original, *_) = timed_scenario
    with pytest.raises(ItineraryError):
        evaluate(source, original, window(arrival="09:00"))

def test_incompatible_request_rejected_without_database_changes(timed_scenario):
    source, (_, early, _, _) = timed_scenario
    with pytest.raises(DemandValidationError):
        create_demand(source.id, early.id, 4, True, itinerary=window())
    assert DemandRequest.query.count() == 0
    assert RequestItinerary.query.count() == 0

def test_schedule_survives_recovery_and_confirmation(timed_scenario):
    source, (original, early, fit, late) = timed_scenario
    demand, athar_pass = create_demand(source.id, original.id, 4, True, itinerary=window())
    assert demand.itinerary.schedule_label == "18 Dec 2026 · 15:00–16:00 UAE time"
    assert process_reservation(demand.id, original.business_id, "decline") == "unmet"
    options = find_recovery_options(demand)
    assert [o["offer_id"] for o in options] == [fit.id]
    assert options[0]["schedule_label"] == "18 Dec 2026 · 15:30–16:30 UAE time"
    assert find_collaboration_plan(demand, allow_split=True) is None
    with pytest.raises(RecoveryTransferError):
        accept_recovery(athar_pass.pass_token, fit.id, 34000)
    token = accept_recovery(athar_pass.pass_token, fit.id, 34000,
                            expected_schedule=options[0]["schedule_label"])
    from app.models import AtharPass
    replacement = AtharPass.query.filter_by(pass_token=token).one().demand_request
    assert replacement.itinerary.window == window()
    assert replacement.itinerary.session_start == 930
    assert process_reservation(replacement.id, fit.business_id, "confirm") == "confirmed"
    assert fit.reserved_capacity == 4
    assert RequestItinerary.query.count() == 2

def test_legacy_unscheduled_behaviour_preserved(timed_scenario):
    source, (original, early, fit, late) = timed_scenario
    demand, _ = create_demand(source.id, original.id, 4, True)
    assert demand.itinerary is None
    assert process_reservation(demand.id, original.business_id, "decline") == "unmet"
    assert [o["offer_id"] for o in find_recovery_options(demand)] == [early.id, fit.id]

def test_planner_http_display_and_server_side_validation(timed_scenario):
    source, (original, early, fit, late) = timed_scenario
    client = current_app.test_client()
    response = client.get(f"/welcome/{source.id}")
    assert response.status_code == 200
    assert b"Plan my time in Al Dhafra" in response.data
    response = client.get(f"/journey/planner?source={source.id}")
    assert response.status_code == 200
    assert b"Time conflict" in response.data
    assert b"Finishes too late" in response.data
    fields = dict(source=source.id, quantity=4, consent="yes", **window().values())
    response = client.post("/journey/planner/request", data=dict(fields, offer_id=early.id), follow_redirects=True)
    assert response.status_code == 200
    assert b"after the session starts" in response.data
    assert DemandRequest.query.count() == 0
    response = client.post("/journey/planner/request", data=dict(fields, offer_id=original.id), follow_redirects=True)
    assert response.status_code == 200
    assert b"Planned visit" in response.data
    assert DemandRequest.query.count() == 1
    assert RequestItinerary.query.count() == 1


def test_all_seeded_festivals_and_experiences_dated():
    from types import SimpleNamespace as N
    from app.services.itinerary_service import FESTIVALS, OFFER_SLOTS, festival_profile, offer_profile
    assert len(FESTIVALS) == 6
    assert len(OFFER_SLOTS) == 9
    for i, (name, record) in enumerate(FESTIVALS.items(), 1):
        festival = N(name=name, id=i, is_demo=True, community=N(name=record[0]))
        dates = festival_profile(festival)
        assert dates["first"] <= dates["last"]
        assert dates["opens"] < dates["closes"]
        for (event, business, title), slot in OFFER_SLOTS.items():
            if event == name:
                offer = N(festival=festival, is_demo=True, business=N(name=business, is_demo=True, community=festival.community), title=title)
                hours = offer_profile(offer)
                assert hours
                assert dates["opens"] <= hours["start"] < hours["end"] <= dates["closes"]


def test_origin_requires_matching_festival_dates(timed_scenario):
    source, (original, *_) = timed_scenario
    with pytest.raises(ItineraryError, match="outside its simulated dates"):
        evaluate(source, original, window(visit_date="2027-04-10"))


def test_destination_date_and_ferry_constraints():
    from types import SimpleNamespace as N
    from app.services.itinerary_service import FESTIVALS
    def event(name, i):
        return N(id=i, name=name, is_demo=True, community=N(name=FESTIVALS[name][0]))
    def offer(festival, business, title):
        return N(festival=festival, active=True, is_demo=True, business=N(name=business, is_demo=True, community=festival.community), title=title)
    liwa = event("Liwa International Festival", 1)
    dates = event("Liwa Dates Festival", 3)
    farm = offer(dates, "Athar Date Farm (Demo)", "Liwa Date Farm Experience")
    future = evaluate(liwa, farm, window())
    assert future["label"] == "Future festival"
    assert future["session_label"] == "11:30–13:00"
    assert future["travel"] is None
    sila = event("Al Sila Marine Festival", 4)
    dalma = event("Historic Dalma Race Festival", 5)
    mirfa = event("Al Dhafra Maritime Festival", 6)
    dhow = offer(dalma, "Athar Maritime Crafts (Demo)", "Traditional Dhow Craft Workshop")
    coast = offer(mirfa, "Athar Coastal Experiences (Demo)", "Coastal Heritage Experience")
    april = window(visit_date="2027-04-10", arrival="09:30", leave_origin="12:00", deadline="18:30")
    missing_route = evaluate(sila, dhow, april)
    assert missing_route["label"] == "Transfer not verified"
    assert missing_route["session_label"] == "14:00–15:30"
    assert missing_route["earliest"] is None
    assert evaluate(sila, coast, april)["fits"]
    original = offer(event("Al Dhafra Festival", 2), "Athar Heritage Crafts (Demo)", "Traditional Sadu Weaving Workshop")
    assert evaluate(sila, original, april)["label"] == "Festival ended"


def test_calendar_visible_on_all_festival_pages(timed_scenario):
    from app.services.itinerary_service import FESTIVALS, festival_profile
    source, offers = timed_scenario
    for name, details in FESTIVALS.items():
        if Festival.query.filter_by(name=name).first():
            continue
        community = Community.query.filter_by(name=details[0]).first()
        if community is None:
            community = Community(name=details[0])
            db.session.add(community)
        db.session.add(Festival(name=name, community=community, is_demo=True))
    db.session.commit()
    client = current_app.test_client()
    page = client.get("/festivals")
    assert page.status_code == 200
    assert page.data.count(b"DEMO SCHEDULE") == 6
    for festival in Festival.query.all():
        profile = festival_profile(festival)
        response = client.get(f"/welcome/{festival.id}")
        assert response.status_code == 200
        assert profile["date_label"].encode() in response.data
        assert profile["hours"].encode() in response.data
        response = client.get(f"/journey/planner?source={festival.id}")
        assert response.status_code == 200
        assert f'value="{profile["first"].isoformat()}"'.encode() in response.data
    response = client.get(f"/festivals/{source.id}")
    assert response.status_code == 200
    assert "15:30–16:30".encode() in response.data


def _thumb_nav(response):
    import re
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    match = re.search(r'<nav class="thumb-navigation[^"]*"[^>]*>(.*?)</nav>', html, re.S)
    assert match is not None
    return match.group(1)


def test_visitor_navigation_has_five_direct_destinations(timed_scenario):
    client = current_app.test_client()
    for route, active in [("/", "/"), ("/festivals", "/festivals"), ("/journey/planner", "/journey/planner"),
                          ("/journey", "/journey"), ("/more", "/more")]:
        navigation = _thumb_nav(client.get(route))
        for target in ("/", "/festivals", "/journey/planner", "/journey", "/more"):
            assert f'href="{target}"' in navigation
        assert f'href="{active}" aria-current="page"' in navigation
        assert navigation.count('aria-current="page"') == 1


def test_more_services_and_welcome_shortcuts(timed_scenario):
    source, offers = timed_scenario
    client = current_app.test_client()
    page = client.get("/more")
    assert page.status_code == 200
    html = page.get_data(as_text=True)
    for target in ("/map", "/discover", "/reverse-tourism", "/insights", "/business/dashboard"):
        assert f'href="{target}"' in html
    response = client.get(f"/welcome/{source.id}")
    assert response.status_code == 200
    assert b"Plan my time in Al Dhafra" in response.data
    assert b"My Athar passes" in response.data
    assert b"Explore more experiences" in response.data
    assert b"Can't find what you want?" in response.data


def test_business_navigation_stays_separate(timed_scenario):
    client = current_app.test_client()
    nav = _thumb_nav(client.get("/business/dashboard"))
    for target in ("/business/dashboard", "/intelligence", "/insights", "/"):
        assert f'href="{target}"' in nav
    assert 'href="/business/dashboard" aria-current="page"' in nav
    assert 'href="/journey/planner"' not in nav
