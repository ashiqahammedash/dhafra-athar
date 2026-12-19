
from flask import (
    Blueprint,
    jsonify,
    render_template,
    request,
    redirect,
    url_for
)

from app import db

from app.models import (
    Community,
    Festival,
    Business,
    Offer,
    DemandRequest,
    AtharPass
)

from app.services.demand_service import (
    create_demand,
    DemandValidationError
)


main = Blueprint("main", __name__)

from app.services.journey_service import (
    journey_source, remember_source, remember_pass, current_passes, resolve_pass
)
from flask_wtf.csrf import CSRFError
from app.services.account_service import account_mode, current_account, visitor_id, require_owned_pass, end_session


@main.app_context_processor
def guided_context():
    endpoint = request.endpoint or ""
    account = current_account()
    business_mode = endpoint.startswith(("main.business_", "main.admin_")) or endpoint in (
        "main.intelligence_dashboard", "main.reverse_tourism_dashboard"
    ) or (endpoint == "main.insights" and bool(session.get("business_id") or (account and account.role in ("business", "admin"))))
    from app.services.itinerary_service import festival_profile, offer_profile
    unread_count = 0
    if account and account.role == "visitor":
        from app.services.companion_service import companion_for_request
        unread_count = companion_for_request(account.id)["unread"]
    return dict(business_mode=business_mode, journey_origin=journey_source(),
                festival_schedule=festival_profile, experience_schedule=offer_profile, account_mode=account_mode(), signed_in_account=account, unread_count=unread_count)


@main.app_errorhandler(CSRFError)
def expired_form(error):
    # Never replay a rejected POST or disable CSRF validation.
    if request.path.startswith("/business/"):
        destination = url_for("main.business_dashboard")
    elif request.path == "/intelligence":
        destination = url_for("main.intelligence_dashboard")
    elif request.path == "/discover":
        destination = url_for("main.discover")
    elif request.path == "/reverse-tourism":
        destination = url_for("main.reverse_tourism")
    else:
        destination = url_for("main.my_journey")
    return render_template("expired_form.html", destination=destination), 400


@main.after_request
def private_journey_pages(response):
    if account_mode() or request.path.startswith(("/pass/", "/business/", "/journey")):
        response.headers["Cache-Control"] = "no-store"
        response.headers["Referrer-Policy"] = "no-referrer"
    return response


@main.route("/journey/planner")
def journey_planner():
    from app.services.itinerary_service import (
        VisitWindow, ItineraryError, validate_origin, evaluate, festival_profile,
        DEMO_FIRST, DEMO_LAST, clock
    )
    sources = [f for f in Festival.query.filter_by(is_demo=True).order_by(Festival.id).all()
               if festival_profile(f)]
    origin = journey_source(request.args.get("source", type=int))
    if origin not in sources:
        origin = sources[0] if sources else None
    initial = festival_profile(origin) if origin else None
    values = dict(visit_date=initial["first"].isoformat() if initial else DEMO_FIRST.isoformat(),
                  arrival=clock(initial["opens"] + 30) if initial else "10:30",
                  leave_origin=clock(initial["opens"] + 180) if initial else "13:00",
                  deadline="17:30")
    values.update({key: request.args.get(key, value) for key, value in values.items()})
    quantity = request.args.get("quantity", default=4, type=int)
    error = None
    cards = []
    source_profile = None
    if origin:
        try:
            if not 1 <= quantity <= 10:
                raise ItineraryError("Choose 1–10 participants.")
            window = VisitWindow.parse(values)
            source_profile = validate_origin(origin, window)
            for offer in Offer.query.filter_by(active=True, is_demo=True).order_by(Offer.id).all():
                if offer.festival_id == origin.id:
                    continue
                result = evaluate(origin, offer, window)
                if not result["session_label"]:
                    continue  # unknown schedules are not offered as timed experiences
                cards.append(dict(offer=offer, result=result, available=max(0, offer.total_capacity - offer.reserved_capacity)))
            cards.sort(key=lambda c: (not c["result"]["fits"], c["result"]["slot_start"], c["offer"].id))
        except ItineraryError as exc:
            error = str(exc)
    calendar = sorted(
        (dict(festival=f, profile=festival_profile(f)) for f in sources),
        key=lambda c: (c["profile"]["first"], c["festival"].id)
    )
    entry = session.get("festival_entry_context", {})
    opened_at = entry.get("opened_at") if origin and entry.get("festival_id") == origin.id else None
    return render_template("journey_planner.html", sources=sources, origin=origin, opened_at=opened_at,
                           source_profile=source_profile, values=values, quantity=quantity,
                           cards=cards, error=error, calendar=calendar,
                           demo_first=DEMO_FIRST.isoformat(), demo_last=DEMO_LAST.isoformat())


@main.route("/journey/planner/request", methods=["POST"])
def request_timed_experience():
    from app.services.itinerary_service import VisitWindow, ItineraryError
    try:
        window = VisitWindow.parse(request.form)
        demand, athar_pass = create_demand(
            source_festival_id=request.form.get("source", type=int),
            offer_id=request.form.get("offer_id", type=int),
            quantity=request.form.get("quantity", type=int),
            consent_given=request.form.get("consent") == "yes",
            itinerary=window, visitor_account_id=visitor_id()
        )
    except (ItineraryError, DemandValidationError) as exc:
        flash(str(exc), "error")
        return redirect(url_for("main.journey_planner",
                                source=request.form.get("source"),
                                **{name: request.form.get(name, "") for name in
                                   ("visit_date", "arrival", "leave_origin", "deadline", "quantity")}), code=303)
    remember_source(demand.source_festival_id)
    remember_pass(athar_pass)
    return redirect(url_for("main.view_pass", token=athar_pass.pass_token), code=303)


@main.route("/journey")
def my_journey():
    return render_template("my_journey.html", passes=current_passes())



# ==========================================
# HOMEPAGE
# ==========================================

@main.route("/")
def home():
    account = current_account()
    if account and account.role == "visitor":
        return redirect(url_for("main.visitor_today"))
    return render_template(
        "index.html",
        community_count=Community.query.count(),
        festival_count=Festival.query.count(),
        offer_count=Offer.query.count()
    )


# ==========================================
# FESTIVAL DISCOVERY
# ==========================================

@main.route("/more")
def visitor_tools():
    return render_template("visitor_tools.html")


@main.route("/festivals")
def festivals():

    festival_list = db.session.scalars(
        db.select(Festival).order_by(Festival.id)
    ).all()

    return render_template(
        "festivals.html",
        festivals=festival_list
    )


@main.route("/map")
def regional_map():
    from app.services.regional_map_service import build_regional_map
    origin = journey_source()
    communities = build_regional_map(origin)
    return render_template("regional_map.html", communities=communities)


@main.route("/festivals/<int:festival_id>")
def festival_detail(festival_id):

    festival = db.get_or_404(
        Festival,
        festival_id
    )

    origin = journey_source()
    if not origin and festival.is_demo:
        origin = remember_source(festival.id)

    offers = Offer.query.filter_by(
        festival_id=festival.id,
        active=True
    ).all()

    other_festivals = Festival.query.filter(
        Festival.id != festival.id
    ).order_by(Festival.id).limit(3).all()

    preview_offers = Offer.query.filter(
        Offer.festival_id != festival.id,
        Offer.festival_id != (origin.id if origin else festival.id),
        Offer.active.is_(True)
    ).order_by(Offer.id).all()

    return render_template(
        "festival_detail.html",
        festival=festival,
        offers=offers,
        other_festivals=other_festivals,
        preview_offers=preview_offers,
        origin_id=origin.id if origin else festival.id
    )


# ==========================================
# OFFER DETAILS
# ==========================================

@main.route("/offers/<int:offer_id>")
def offer_detail(offer_id):

    offer = db.get_or_404(
        Offer,
        offer_id
    )

    origin = journey_source(request.args.get("source", type=int))
    source_id = origin.id if origin and origin.id != offer.festival_id else None

    source_festivals = Festival.query.filter(
        Festival.id != offer.festival_id
    ).order_by(Festival.id).all()

    return render_template(
        "offer_detail.html",
        offer=offer,
        source_festivals=source_festivals,
        selected_source=source_id,
        error=None
    )


# ==========================================
# ATHAR EXCHANGE - DEMAND SUBMISSION
# ==========================================

@main.route("/demand", methods=["POST"])
def submit_demand():

    offer_id = request.form.get(
        "offer_id",
        type=int
    )

    source_festival_id = request.form.get(
        "source_festival_id",
        type=int
    )

    quantity = request.form.get(
        "quantity",
        type=int
    )

    consent_given = (
        request.form.get("consent") == "yes"
    )

    offer = db.get_or_404(
        Offer,
        offer_id
    )

    try:

        demand, athar_pass = create_demand(
            source_festival_id=source_festival_id,
            offer_id=offer_id,
            quantity=quantity,
            consent_given=consent_given, visitor_account_id=visitor_id()
        )

        remember_source(source_festival_id)
        remember_pass(athar_pass)
        return redirect(
            url_for(
                "main.view_pass",
                token=athar_pass.pass_token
            )
        )

    except DemandValidationError as error:

        source_festivals = Festival.query.filter(
            Festival.id != offer.festival_id
        ).order_by(Festival.id).all()

        return render_template(
            "offer_detail.html",
            offer=offer,
            source_festivals=source_festivals,
            selected_source=source_festival_id,
            error=str(error)
        ), 400


# ==========================================
# ATHAR PASS
# ==========================================

@main.route("/pass/<token>")
def view_pass(token):

    athar_pass = AtharPass.query.filter_by(
        pass_token=token
    ).first_or_404()

    require_owned_pass(athar_pass)

    from app.services.recovery_service import (
        find_recovery_options
    )

    from app.models import RecoveryTransfer

    demand = athar_pass.demand_request

    active = resolve_pass(athar_pass)
    if not active:
        abort(409, description="This journey needs assistance.")
    remember_pass(athar_pass)
    if active.id != athar_pass.id:
        return redirect(url_for("main.view_pass", token=active.pass_token))

    incoming = RecoveryTransfer.query.filter_by(
        replacement_demand_id=demand.id
    ).first()

    recovery_origin = (
        db.session.get(
            DemandRequest,
            incoming.original_demand_id
        )
        if incoming else None
    )

    recovery_options = find_recovery_options(demand)

    from app.services.collaboration_service import (
        find_collaboration_plan
    )

    collaboration_requested = (
        request.args.get("allow_split") == "yes"
    )

    collaboration_plan = find_collaboration_plan(
        demand,
        allow_split=collaboration_requested
    )

    return render_template(
        "athar_pass.html",
        athar_pass=athar_pass,
        demand=demand,
        recovery_options=recovery_options,
        recovery_origin=recovery_origin,
        collaboration_requested=collaboration_requested,
        collaboration_plan=collaboration_plan
    )


@main.route("/pass/<token>/receipt")
def impact_receipt(token):
    from app.services.impact_receipt_service import build_impact_receipt
    athar_pass = AtharPass.query.filter_by(pass_token=token).first_or_404()
    require_owned_pass(athar_pass)
    active = resolve_pass(athar_pass)
    if not active:
        abort(404)
    receipt = build_impact_receipt(active)
    if not receipt:
        abort(404, description="An impact receipt is available only after a valid completed experience.")
    if active.id != athar_pass.id:
        return redirect(url_for("main.impact_receipt", token=active.pass_token))
    remember_pass(active)
    return render_template("impact_receipt.html", receipt=receipt)


# ==========================================
# APPLICATION HEALTH
# ==========================================

@main.route("/health")
def health():

    return jsonify({
        "application": "Dhafra Athar",
        "status": "healthy",
        "version": "0.3.1",
        "communities": Community.query.count(),
        "festivals": Festival.query.count(),
        "businesses": Business.query.count(),
        "offers": Offer.query.count(),
        "demand_requests": DemandRequest.query.count(),
        "athar_passes": AtharPass.query.count()
    })

# ==========================================
# ATHAR BUSINESS - DASHBOARD
# ==========================================

from app.services.business_service import (
    get_business_dashboard
)


@main.route("/business/dashboard")
def business_dashboard():

    businesses = Business.query.order_by(
        Business.id
    ).all()

    if not businesses:

        return "No businesses available.", 404

    business_id = request.args.get(
        "business_id",
        default=session.get("business_id", businesses[0].id),
        type=int
    )

    account = current_account()
    if account_mode() and account and account.role == "business":
        business_id = account.business_id if "business_id" not in request.args else request.args.get("business_id", type=int)
        if business_id != account.business_id:
            abort(403)
        businesses = [item for item in businesses if item.id == business_id]

    result = get_business_dashboard(business_id)

    if result is None:

        return "Business not found.", 404

    business = result["business"]

    return render_template(
        "business_dashboard.html",
        businesses=businesses,
        business=result["business"],
        requests=sorted(result["requests"], key=lambda item: {"requested": 0, "confirmed": 1}.get(item.status, 2)),
        metrics=result["metrics"],
        source_counts=result["source_counts"],
        can_manage=can_manage_business(business.id),
        can_login=not account_mode() and bool(demo_password(business.id))
            and is_local_demo()
            and business.is_demo
    )


# ==========================================
# LOCAL DEMO BUSINESS AUTHENTICATION
# ==========================================

import os
import json
import hmac

from flask import abort, flash, session

from app.services.reservation_service import (
    process_reservation,
    ReservationError
)


def is_local_demo():

    return request.remote_addr in (
        "127.0.0.1", "::1"
    )


def demo_password(business_id):

    try:
        passwords = json.loads(
            os.environ.get(
                "ATHAR_DEMO_BUSINESS_PASSWORDS", "{}"
            )
        )

        password = passwords.get(str(business_id))

        return password if isinstance(password, str) else None

    except (ValueError, AttributeError):
        return None


def reset_business_session():
    visitor_keys = ("visitor_source_id", "visitor_passes", "discovery_visitor_key",
                    "reverse_tourism_visitor_key")
    visitor_context = {key: session[key] for key in visitor_keys if key in session}
    session.clear()
    session.update(visitor_context)


def managed_business_id():
    if account_mode():
        account = current_account()
        return account.business_id if account and account.role == "business" else None
    return session.get("business_id")


def can_manage_business(business_id):
    if account_mode():
        return business_id is not None and managed_business_id() == business_id
    return (
        is_local_demo()
        and bool(demo_password(business_id))
        and session.get("business_id") == business_id
    )


@main.route("/business/login", methods=["POST"])
def business_login():

    if account_mode() or not is_local_demo():
        abort(403)

    business_id = request.form.get(
        "business_id", type=int
    )

    business = db.get_or_404(Business, business_id)

    if not business.is_demo:
        abort(403)

    expected = demo_password(business_id)

    supplied = request.form.get("password", "")

    if not expected or not hmac.compare_digest(
        supplied.encode(), expected.encode()
    ):

        session.pop("business_id", None)

        flash("Invalid business credentials.", "error")

    else:

        reset_business_session()
        session["business_id"] = business_id

        flash("Business access granted.", "success")

    return redirect(url_for(
        "main.business_dashboard",
        business_id=business_id
    ))


@main.route("/business/logout", methods=["POST"])
def business_logout():
    if account_mode():
        end_session()
        return redirect(url_for("main.account_login", role="business"), code=303)
    reset_business_session()

    return redirect(url_for(
        "main.business_dashboard"
    ))


# ==========================================
# BUSINESS RESERVATION ACTIONS
# ==========================================

@main.route(
    "/business/reservation/<int:demand_id>",
    methods=["POST"]
)
def business_reservation(demand_id):

    business_id = managed_business_id()

    if not business_id or not can_manage_business(
        business_id
    ):
        abort(403)

    demand = db.get_or_404(DemandRequest, demand_id)

    if (
        demand.offer.business_id != business_id
        or not demand.is_demo
        or not demand.offer.is_demo
        or not demand.offer.business.is_demo
    ):
        abort(403)

    action = request.form.get("action")

    try:

        result = process_reservation(
            demand_id, business_id, action
        )

        if result == "confirmed":

            flash(
                "Reservation confirmed. Capacity allocated.",
                "success"
            )

        else:

            flash(
                "Request retained for Athar Recover.",
                "success"
            )

    except ReservationError as error:

        flash(str(error), "error")

    return redirect(url_for(
        "main.business_dashboard",
        business_id=business_id
    ))


# ==========================================
# CUSTOMER RECOVERY ACCEPTANCE
# ==========================================

from app.services.recovery_transfer_service import (
    accept_recovery,
    RecoveryTransferError
)


@main.route(
    "/pass/<token>/recover",
    methods=["POST"]
)
def select_recovery(token):

    athar_pass = AtharPass.query.filter_by(
        pass_token=token
    ).first_or_404()
    require_owned_pass(athar_pass)

    offer_id = request.form.get(
        "offer_id", type=int
    )

    quoted_total = request.form.get(
        "quoted_total_fils", type=int
    )

    if request.form.get("consent") != "yes":
        abort(400, description="Recovery consent is required.")

    if offer_id is None or quoted_total is None:
        abort(400)

    try:

        new_token = accept_recovery(
            token,
            offer_id,
            quoted_total,
            expected_schedule=request.form.get("expected_schedule")
        )

        flash(
            "Alternative requested. Awaiting "
            "confirmation from the receiving business.",
            "success"
        )

        return redirect(url_for(
            "main.view_pass",
            token=new_token
        ), code=303)

    except RecoveryTransferError as error:

        flash(str(error), "error")

        return redirect(url_for(
            "main.view_pass",
            token=token
        ), code=303)


# ==========================================
# ATHAR PASS QR AND REDEMPTION
# ==========================================

from io import BytesIO

import qrcode

from flask import send_file

from app.services.redemption_service import (
    redeem_pass,
    pass_is_current,
    RedemptionError
)


@main.route("/pass/<token>/qr")
def pass_qr(token):

    athar_pass = AtharPass.query.filter_by(
        pass_token=token
    ).first_or_404()

    require_owned_pass(athar_pass)
    if (
        athar_pass.status != "confirmed"
        or athar_pass.demand_request.status != "confirmed"
        or not pass_is_current(athar_pass)
    ):
        abort(403)

    image = qrcode.make(athar_pass.pass_token)

    buffer = BytesIO()

    image.save(buffer, format="PNG")

    buffer.seek(0)

    response = send_file(
        buffer,
        mimetype="image/png",
        max_age=0
    )

    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"

    return response


@main.route("/business/redeem", methods=["POST"])
def business_redeem():

    business_id = managed_business_id()

    if not business_id or not can_manage_business(
        business_id
    ):
        abort(403)

    if request.form.get("completed") != "yes":
        abort(400, description="Completion confirmation required.")

    token = request.form.get("pass_token", "").strip()
    # Local demonstration shortcut: select the exact confirmed reservation.
    # The same redemption service still validates ownership, status, expiry,
    # duplicate completion and simulated transaction recording.
    if "demand_id" in request.form:
        demand_id = request.form.get("demand_id", type=int)
        demand = db.get_or_404(DemandRequest, demand_id)
        if (demand.offer.business_id != business_id or not demand.is_demo
                or not demand.offer.is_demo or not demand.offer.business.is_demo):
            abort(403)
        if not demand.athar_pass:
            abort(400, description="Reservation has no pass.")
        token = demand.athar_pass.pass_token

    try:

        redeem_pass(token, business_id)

        flash(
            "Experience completed successfully. "
            "Simulated economic outcome recorded.",
            "success"
        )

    except RedemptionError as error:

        flash(str(error), "error")

    return redirect(url_for(
        "main.business_dashboard",
        business_id=business_id
    ), code=303)


@main.route("/insights")
def insights():
    from app.services.impact_service import (
        get_regional_impact
    )

    return render_template(
        "insights.html",
        impact=get_regional_impact()
    )


# ==========================================
# ATHAR DISCOVER ROUTES
# ==========================================

@main.route("/discover", methods=["GET", "POST"])
def discover():

    import secrets

    from app.models import Community, Festival

    from app.services.discovery_service import (
        EXPERIENCES,
        matching_offers,
        register_interest,
        get_emerging_opportunities,
        DiscoveryError
    )

    values = (
        request.form if request.method == "POST"
        else request.args
    )

    origin = journey_source(values.get("source", type=int))
    source_id = (values.get("source", type=int) if request.method == "POST"
                 else origin.id if origin else None)

    community_id = values.get(
        "community", type=int
    )

    experience_key = values.get(
        "experience", ""
    )

    if request.method == "POST":

        visitor_key = f"account:{visitor_id():032x}" if account_mode() else session.get("discovery_visitor_key")

        if not visitor_key:

            visitor_key = secrets.token_urlsafe(24)

            session["discovery_visitor_key"] = visitor_key

        try:

            register_interest(
                source_festival_id=source_id,
                community_id=community_id,
                experience_key=experience_key,
                quantity=values.get("quantity", ""),
                budget_aed=values.get("budget", ""),
                consent_given=(
                    values.get("consent") == "yes"
                ),
                visitor_key=visitor_key
            )

            remember_source(source_id)
            flash(
                "Your interest has been recorded. "
                "Thank you for helping local communities.",
                "success"
            )

        except DiscoveryError as error:

            flash(str(error), "error")

        return redirect(
            url_for(
                "main.discover",
                source=source_id,
                community=community_id,
                experience=experience_key
            ),
            code=303
        )

    source = (
        db.session.get(Festival, source_id)
        if source_id else None
    )

    community = (
        db.session.get(Community, community_id)
        if community_id else None
    )

    searched = bool(
        source
        and source.is_demo
        and community
        and experience_key in EXPERIENCES
    )

    offers = (
        matching_offers(experience_key, community_id)
        if searched else []
    )

    return render_template(
        "discover.html",
        experiences=EXPERIENCES,
        festivals=Festival.query.filter_by(
            is_demo=True
        ).order_by(Festival.name).all(),
        communities=Community.query.order_by(
            Community.name
        ).all(),
        source_id=source_id,
        community_id=community_id,
        experience_key=experience_key,
        searched=searched,
        offers=offers,
        opportunities=get_emerging_opportunities()
    )


# ==========================================
# ATHAR AI INTELLIGENCE
# ==========================================

@main.route("/business/opportunity-lab")
def business_opportunity_lab():
    from app.services.opportunity_lab_service import simulate_recovery

    if not account_mode() and not is_local_demo():
        abort(403)

    festivals = Festival.query.filter_by(is_demo=True).order_by(Festival.id).all()
    offers = (Offer.query.join(Business).join(Festival, Offer.festival_id == Festival.id)
              .filter(Offer.is_demo.is_(True), Offer.active.is_(True),
                      Business.is_demo.is_(True), Festival.is_demo.is_(True),
                      Offer.price_fils >= 0).order_by(Offer.id).all())
    source_id = request.args.get("source", type=int)
    offer_id = request.args.get("offer", type=int)
    quantity = request.args.get("quantity", "4")
    allow_split = request.args.get("split") == "yes"
    result, error = None, None
    if "run" in request.args:
        source = next((item for item in festivals if item.id == source_id), None)
        offer = next((item for item in offers if item.id == offer_id), None)
        try:
            if quantity not in tuple(str(i) for i in range(1, 11)):
                raise ValueError("Enter a whole number from 1 to 10.")
            result = simulate_recovery(source, offer, int(quantity), allow_split)
        except ValueError as exc:
            error = str(exc)
    else:
        if offers:
            offer_id = offers[0].id
            source_id = next((item.id for item in festivals if item.id != offers[0].festival_id), None)
    return render_template("opportunity_lab.html", festivals=festivals, offers=offers,
                           source_id=source_id, offer_id=offer_id, quantity=quantity,
                           allow_split=allow_split, result=result, error=error), (400 if error else 200)


@main.route("/intelligence", methods=["GET", "POST"])
def intelligence_dashboard():
    from app.services.visual_intelligence_service import (
        get_visual_intelligence
    )


    import os
    import time

    from flask import current_app
    from threading import Lock

    from app.services.intelligence_service import (
        build_intelligence_context,
        generate_intelligence_brief
    )

    if not account_mode() and not is_local_demo():
        abort(403)

    account = current_account()
    if account_mode() and account and account.role == "business":
        if request.method == "POST":
            abort(403)  # Regional AI report is an administrator-only operation.
        from app.services.action_board_service import build_action_board
        return render_template("business_intelligence.html",
                               action_board=build_action_board(build_intelligence_context(), business_id=account.business_id))
    state = current_app.extensions.setdefault(
        "athar_intelligence",
        {
            "lock": Lock(),
            "result": None,
            "last_attempt": None,
            "generated_at": None
        }
    )

    if request.method == "POST":

        if not os.environ.get("OPENAI_API_KEY"):

            flash(
                "AI provider is not configured.",
                "error"
            )

        elif not state["lock"].acquire(blocking=False):

            flash(
                "An intelligence report is being generated.",
                "error"
            )

        else:

            try:

                now = time.monotonic()

                last = state["last_attempt"]

                if last is not None and now - last < 30:

                    flash(
                        "Please allow 30 seconds between reports.",
                        "error"
                    )

                else:

                    state["last_attempt"] = now

                    state["result"] = (
                        generate_intelligence_brief()
                    )

                    state["generated_at"] = time.strftime(
                        "%Y-%m-%d %H:%M:%S UTC",
                        time.gmtime()
                    )

                    flash(
                        "Intelligence report generated.",
                        "success"
                    )

            except Exception:

                flash(
                    "AI generation is temporarily unavailable. "
                    "Database intelligence remains accessible.",
                    "error"
                )

            finally:

                state["lock"].release()

        return redirect(
            url_for("main.intelligence_dashboard"),
            code=303
        )

    from app.services.action_board_service import build_action_board

    context = build_intelligence_context()
    return render_template(
        "intelligence.html",
        visual=get_visual_intelligence(),
        context=context,
        action_board=build_action_board(context),
        result=state["result"],
        generated_at=state["generated_at"],
        configured=bool(
            os.environ.get("OPENAI_API_KEY")
        ),
        model=os.environ.get(
            "ATHAR_AI_MODEL",
            "gpt-6.1-terra"
        )
    )


# ==========================================
# ATHAR REVERSE TOURISM
# ==========================================

@main.route(
    "/reverse-tourism",
    methods=["GET", "POST"]
)
def reverse_tourism():

    import secrets

    from flask import session

    from app.models import Festival

    from app.services.reverse_tourism_service import (
        HOME_CITIES,
        INTEREST_CATEGORIES,
        FREQUENCIES,
        register_future_interest,
        ReverseTourismError
    )

    if request.method == "POST":

        visitor_key = f"account:{visitor_id():032x}" if account_mode() else session.get("reverse_tourism_visitor_key")

        if not visitor_key:

            visitor_key = secrets.token_hex(24)

            session[
                "reverse_tourism_visitor_key"
            ] = visitor_key

        try:

            register_future_interest(
                source_festival_id=request.form.get(
                    "source_festival_id", type=int
                ),
                home_city=request.form.get(
                    "home_city", ""
                ),
                interest_category=request.form.get(
                    "interest_category", ""
                ),
                preferred_frequency=request.form.get(
                    "preferred_frequency", ""
                ),
                budget_aed=request.form.get(
                    "budget_aed", ""
                ),
                consent_given=(
                    request.form.get("consent") == "yes"
                ),
                visitor_key=visitor_key
            )

            remember_source(request.form.get("source_festival_id", type=int))
            flash(
                "Your future interest has been registered. "
                "Thank you for staying connected with Al Dhafra.",
                "success"
            )

        except ReverseTourismError as error:

            flash(str(error), "error")

        return redirect(
            url_for("main.reverse_tourism"),
            code=303
        )

    festivals = Festival.query.filter_by(
        is_demo=True
    ).order_by(Festival.name).all()

    origin = journey_source(request.args.get("source", type=int))
    return render_template(
        "reverse_tourism.html",
        source_id=origin.id if origin else None,
        festivals=festivals,
        cities=HOME_CITIES,
        categories=INTEREST_CATEGORIES,
        frequencies=FREQUENCIES
    )


@main.route("/reverse-tourism/dashboard")
def reverse_tourism_dashboard():

    from app.services.reverse_tourism_service import (
        get_reverse_tourism_summary
    )

    if not account_mode() and not is_local_demo():
        abort(403)

    return render_template(
        "reverse_tourism_dashboard.html",
        summary=get_reverse_tourism_summary()
    )


# ==========================================
# ATHAR SMART FESTIVAL ENTRY
# ==========================================

@main.route("/welcome/<int:festival_id>")
def festival_welcome(festival_id):

    from app.models import Festival

    festival = Festival.query.filter_by(
        id=festival_id,
        is_demo=True
    ).first_or_404()

    remember_source(festival.id)
    from datetime import datetime, timezone, timedelta
    opened = datetime.now(timezone(timedelta(hours=4)))
    session["festival_entry_context"] = {"festival_id": festival.id, "opened_at": opened.isoformat(timespec="seconds")}
    return render_template(
        "festival_welcome.html",
        festival=festival,
        entry_opened=opened.strftime("%d %b %Y, %H:%M:%S")
    )


# ==========================================
# ATHAR FESTIVAL QR GENERATOR
# ==========================================

@main.route("/festival-qr/<int:festival_id>")
def festival_qr(festival_id):

    import io
    import os
    import qrcode

    from flask import send_file
    from app.models import Festival

    festival = Festival.query.filter_by(
        id=festival_id,
        is_demo=True
    ).first_or_404()

    base_url = os.environ.get(
        "ATHAR_PUBLIC_URL",
        "http://127.0.0.1:5000"
    ).rstrip("/")

    welcome_url = base_url + url_for(
        "main.festival_welcome",
        festival_id=festival.id
    )

    qr = qrcode.QRCode(
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=12,
        border=4
    )

    qr.add_data(welcome_url)
    qr.make(fit=True)

    image = qr.make_image(
        fill_color="#173e38",
        back_color="white"
    )

    buffer = io.BytesIO()

    image.save(buffer, format="PNG")
    buffer.seek(0)

    return send_file(
        buffer,
        mimetype="image/png",
        max_age=0
    )


from app.account_routes import register_account_routes
register_account_routes(main)

from app.passport_routes import register_passport_routes
register_passport_routes(main)

from app.companion_routes import register_companion_routes
register_companion_routes(main)
