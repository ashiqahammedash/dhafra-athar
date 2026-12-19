"""Visitor passport routes; account identity is always obtained server-side."""
from flask import abort, flash, redirect, render_template, request, url_for
import base64
from io import BytesIO
from datetime import datetime, timezone, timedelta
import qrcode
from app import db
from app.models import Community, VerifiedCommunityStamp, UserAccount
from app.services.account_service import account_mode, visitor_id, current_account
from app.services.passport_service import passport_data, stamp_community, PILOT_COMMUNITIES
from app.services.checkin_service import issue_checkin, validate_checkin, CheckInError


def register_passport_routes(main):
    @main.route("/passport")
    def visitor_passport():
        if not account_mode():
            abort(404)
        account_id = visitor_id()
        if not account_id:
            abort(403)
        return render_template("visitor_passport.html", passport=passport_data(account_id))

    @main.route("/passport/stamp/<int:community_id>", methods=["POST"])
    def passport_stamp(community_id):
        if not account_mode():
            abort(404)
        account_id = visitor_id()
        if not account_id:
            abort(403)
        community = db.get_or_404(Community, community_id)
        if community.name not in PILOT_COMMUNITIES:
            abort(404)
        if request.form.get("explored") != "yes":
            abort(400, description="Exploration acknowledgment required.")
        created = stamp_community(account_id, community.id)
        flash(f"{community.name} added to your exploration history. A verified check-in is still needed for passport credit." if created else
              f"Your {community.name} exploration is already saved.", "success")
        return redirect(url_for("main.visitor_passport", _anchor=f"passport-community-{community.id}"), code=303)


    @main.route("/passport/checkin/<int:community_id>", methods=["POST"])
    def passport_checkin(community_id):
        account_id = visitor_id() if account_mode() else None
        if not account_id:
            abort(403)
        if request.form.get("request_checkin") != "yes":
            abort(400)
        try:
            raw, challenge = issue_checkin(account_id, community_id)
        except CheckInError as exc:
            flash(str(exc), "info")
            return redirect(url_for("main.visitor_passport"), code=303)
        image = qrcode.make(raw)
        output = BytesIO()
        image.save(output, format="PNG")
        qr_image = base64.b64encode(output.getvalue()).decode("ascii")
        community = db.get_or_404(Community, community_id)
        expires = datetime.fromtimestamp(challenge.expires_at, timezone(timedelta(hours=4)))
        return render_template("passport_checkin.html", community=community, raw_code=raw,
                               qr_image=qr_image, expires=expires.strftime("%H:%M:%S UAE time"))

    @main.route("/business/check-in", methods=["GET", "POST"])
    def business_checkin():
        actor = current_account() if account_mode() else None
        if not actor or actor.role not in ("business", "admin"):
            abort(403)
        if actor.role == "business":
            if not actor.business or not actor.business.is_demo or actor.business.community.name not in PILOT_COMMUNITIES:
                abort(403)
            communities = [actor.business.community]
        else:
            communities = Community.query.filter(Community.name.in_(PILOT_COMMUNITIES)).order_by(Community.name).all()
        error = None
        if request.method == "POST":
            if request.form.get("attested") != "yes":
                error = "Confirm the visitor is present for the simulated check-in."
            else:
                try:
                    stamp = validate_checkin(actor.id, request.form.get("community_id", type=int),
                                             request.form.get("code", ""))
                    community = db.session.get(Community, stamp.community_id)
                    flash(f"Verified demo check-in recorded for {community.name}.", "success")
                    return redirect(url_for("main.business_checkin"), code=303)
                except CheckInError as exc:
                    error = str(exc)
        history = VerifiedCommunityStamp.query
        if actor.role == "business":
            history = history.filter_by(validator_business_id=actor.business_id)
        recent = []
        uae = timezone(timedelta(hours=4))
        for row in history.order_by(VerifiedCommunityStamp.verified_at.desc()).limit(20):
            guest = db.session.get(UserAccount, row.account_id)
            place = db.session.get(Community, row.community_id)
            verifier = db.session.get(UserAccount, row.validator_account_id)
            when = row.verified_at if row.verified_at.tzinfo else row.verified_at.replace(tzinfo=timezone.utc)
            recent.append(dict(visitor=guest.display_name if guest else "Visitor", community=place.name if place else "Community",
                               verifier=verifier.display_name if verifier else "Operator",
                               when=when.astimezone(uae).strftime("%d %b %Y · %H:%M UAE time")))
        return render_template("business_checkin.html", communities=communities, error=error,
                               history=recent), (400 if error else 200)

    @main.route("/golden-circle")
    def golden_circle():
        account_id = visitor_id() if account_mode() else None
        if not account_id:
            abort(403)
        return render_template("golden_circle.html", passport=passport_data(account_id))

    @main.route("/golden-circle/certificate")
    def golden_certificate():
        account_id = visitor_id() if account_mode() else None
        if not account_id:
            abort(403)
        passport = passport_data(account_id)
        if passport["tier"] != "Golden":
            abort(403)
        return render_template("golden_certificate.html", passport=passport)
