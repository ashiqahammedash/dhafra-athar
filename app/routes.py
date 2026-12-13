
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


# ==========================================
# HOMEPAGE
# ==========================================

@main.route("/")
def home():

    festivals = db.session.scalars(
        db.select(Festival).order_by(Festival.id)
    ).all()

    return render_template(
        "index.html",
        festivals=festivals,
        community_count=Community.query.count(),
        festival_count=Festival.query.count(),
        offer_count=Offer.query.count()
    )


# ==========================================
# FESTIVAL DISCOVERY
# ==========================================

@main.route("/festivals")
def festivals():

    festival_list = db.session.scalars(
        db.select(Festival).order_by(Festival.id)
    ).all()

    return render_template(
        "festivals.html",
        festivals=festival_list
    )


@main.route("/festivals/<int:festival_id>")
def festival_detail(festival_id):

    festival = db.get_or_404(
        Festival,
        festival_id
    )

    offers = Offer.query.filter_by(
        festival_id=festival.id,
        active=True
    ).all()

    other_festivals = Festival.query.filter(
        Festival.id != festival.id
    ).order_by(Festival.id).limit(3).all()

    preview_offers = Offer.query.filter(
        Offer.festival_id != festival.id,
        Offer.active.is_(True)
    ).order_by(Offer.id).all()

    return render_template(
        "festival_detail.html",
        festival=festival,
        offers=offers,
        other_festivals=other_festivals,
        preview_offers=preview_offers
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

    source_id = request.args.get(
        "source",
        type=int
    )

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
            consent_given=consent_given
        )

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

    from app.services.recovery_service import (
        find_recovery_options
    )

    from app.models import RecoveryTransfer

    demand = athar_pass.demand_request

    outgoing = RecoveryTransfer.query.filter_by(
        original_demand_id=demand.id
    ).first()

    if outgoing:

        replacement = db.session.get(
            DemandRequest,
            outgoing.replacement_demand_id
        )

        if replacement and replacement.athar_pass:

            return redirect(url_for(
                "main.view_pass",
                token=replacement.athar_pass.pass_token
            ))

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
        default=businesses[0].id,
        type=int
    )

    result = get_business_dashboard(business_id)

    if result is None:

        return "Business not found.", 404

    business = result["business"]

    return render_template(
        "business_dashboard.html",
        businesses=businesses,
        business=result["business"],
        requests=result["requests"],
        metrics=result["metrics"],
        source_counts=result["source_counts"],
        can_manage=can_manage_business(business.id),
        can_login=bool(demo_password(business.id))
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


def can_manage_business(business_id):

    return (
        is_local_demo()
        and bool(demo_password(business_id))
        and session.get("business_id") == business_id
    )


@main.route("/business/login", methods=["POST"])
def business_login():

    if not is_local_demo():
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

        session.clear()
        session["business_id"] = business_id

        flash("Business access granted.", "success")

    return redirect(url_for(
        "main.business_dashboard",
        business_id=business_id
    ))


@main.route("/business/logout", methods=["POST"])
def business_logout():

    session.clear()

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

    business_id = session.get("business_id")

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

    AtharPass.query.filter_by(
        pass_token=token
    ).first_or_404()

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
            quoted_total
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

    business_id = session.get("business_id")

    if not business_id or not can_manage_business(
        business_id
    ):
        abort(403)

    if request.form.get("completed") != "yes":
        abort(400, description="Completion confirmation required.")

    token = request.form.get("pass_token", "").strip()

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

    source_id = values.get("source", type=int)

    community_id = values.get(
        "community", type=int
    )

    experience_key = values.get(
        "experience", ""
    )

    if request.method == "POST":

        visitor_key = session.get(
            "discovery_visitor_key"
        )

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

    if not is_local_demo():
        abort(403)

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

    return render_template(
        "intelligence.html",
        visual=get_visual_intelligence(),
        context=build_intelligence_context(),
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

        visitor_key = session.get(
            "reverse_tourism_visitor_key"
        )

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

    return render_template(
        "reverse_tourism.html",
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

    if not is_local_demo():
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

    return render_template(
        "festival_welcome.html",
        festival=festival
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
