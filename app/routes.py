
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

    return render_template(
        "athar_pass.html",
        athar_pass=athar_pass,
        demand=athar_pass.demand_request
    )


# ==========================================
# APPLICATION HEALTH
# ==========================================

@main.route("/health")
def health():

    return jsonify({
        "application": "Dhafra Athar",
        "status": "healthy",
        "version": "0.3.0",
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

    return render_template(
        "business_dashboard.html",
        businesses=businesses,
        business=result["business"],
        requests=result["requests"],
        metrics=result["metrics"],
        source_counts=result["source_counts"]
    )
