"""Visitor passport routes; account identity is always obtained server-side."""
from flask import abort, flash, redirect, render_template, request, url_for
from app import db
from app.models import Community
from app.services.account_service import account_mode, visitor_id
from app.services.passport_service import passport_data, stamp_community, PILOT_COMMUNITIES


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
        flash(f"{community.name} exploration stamp collected!" if created else
              f"Your {community.name} exploration stamp is already saved.", "success")
        return redirect(url_for("main.visitor_passport", _anchor=f"passport-community-{community.id}"), code=303)
