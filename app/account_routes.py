"""Account pages are registered on the existing main blueprint."""
from flask import abort, flash, redirect, render_template, request, session, url_for
from app import db
from app.models import Business, UserAccount, AccountSession
from app.services.account_service import (
    AccountError, account_mode, create_account, current_account, end_session, sign_in,
)


def register_account_routes(main):
    @main.before_request
    def account_access():
        if not account_mode():
            # Never expose the old password switcher on a non-loopback request.
            if request.remote_addr not in ("127.0.0.1", "::1"):
                abort(403)
            return
        endpoint = request.endpoint or ""
        # Old demo form must not offer an alternate path into private data.
        if endpoint == "main.business_login":
            abort(403)
        visitors = {"main.my_journey", "main.submit_demand", "main.request_timed_experience",
                    "main.view_pass", "main.impact_receipt", "main.pass_qr", "main.select_recovery",
                    "main.visitor_passport", "main.passport_stamp", "main.visitor_today",
                    "main.visitor_notifications", "main.notification_read", "main.passport_checkin",
                    "main.golden_circle", "main.golden_certificate"}
        interest_post = endpoint in ("main.discover", "main.reverse_tourism") and request.method == "POST"
        providers = {"main.business_dashboard", "main.business_reservation", "main.business_redeem",
                     "main.business_logout", "main.business_checkin", "main.business_opportunity_lab", "main.intelligence_dashboard",
                     "main.reverse_tourism_dashboard"}
        required = ({"visitor"} if endpoint in visitors or interest_post else
                    {"business", "admin"} if endpoint in providers else
                    {"admin"} if endpoint in ("main.admin_dashboard", "main.admin_review_account", "main.admin_announcements",
                                                        "main.admin_withdraw_announcement") else None)
        if required is None:
            return
        account = current_account()
        if not account:
            # Pass tokens must not be copied into login redirect URLs.
            role = "visitor" if required == {"visitor"} else "admin" if required == {"admin"} else "business"
            flash("Sign in to continue.", "info")
            return redirect(url_for("main.account_login", role=role), code=303)
        if account.role not in required:
            abort(403)
        if endpoint in ("main.business_reservation", "main.business_redeem") and account.role != "business":
            abort(403)

    def portal_home(account):
        return redirect(url_for({"visitor": "main.visitor_today", "business": "main.business_dashboard",
                                 "admin": "main.admin_dashboard"}[account.role]), code=303)

    @main.route("/login/<role>", methods=["GET", "POST"])
    def account_login(role):
        if not account_mode() or role not in ("visitor", "business", "admin"):
            abort(404)
        account = current_account()
        if account:
            if account.role == role:
                return portal_home(account)
            flash("Sign out before switching account portals.", "info")
            return redirect(url_for("main.account_profile"), code=303)
        error = None
        if request.method == "POST":
            # A guest's selected festival can survive visitor sign-in, but never
            # import old bearer passes or another account's personal records.
            source = session.get("visitor_source_id")
            entry = session.get("festival_entry_context")
            try:
                account = sign_in(request.form.get("email", ""), request.form.get("password", ""), role)
                if role == "visitor":
                    if source:
                        session["visitor_source_id"] = source
                    if entry:
                        session["festival_entry_context"] = entry
                return portal_home(account)
            except AccountError as exc:
                error = str(exc)
        return render_template("account_login.html", role=role, error=error), (400 if error else 200)

    @main.route("/register/<role>", methods=["GET", "POST"])
    def account_register(role):
        if not account_mode() or role not in ("visitor", "business"):
            abort(404)
        if current_account():
            return redirect(url_for("main.account_profile"), code=303)
        error = None
        if request.method == "POST":
            try:
                create_account(request.form.get("email", ""), request.form.get("name", ""),
                               request.form.get("password", ""), role,
                               request.form.get("business_id", type=int) if role == "business" else None)
                flash("Account created. Sign in to continue." if role == "visitor" else
                      "Business application submitted. An administrator must approve it before you can sign in.", "success")
                return redirect(url_for("main.account_login", role=role), code=303)
            except AccountError as exc:
                error = str(exc)
        businesses = Business.query.filter_by(is_demo=True).order_by(Business.name).all() if role == "business" else []
        return render_template("account_register.html", role=role, businesses=businesses, error=error), (400 if error else 200)

    @main.route("/account")
    def account_profile():
        if not account_mode():
            abort(404)
        account = current_account()
        if not account:
            return redirect(url_for("main.account_login", role="visitor"), code=303)
        return render_template("account_profile.html", profile=account)

    @main.route("/logout", methods=["POST"])
    def account_logout():
        if not account_mode():
            abort(404)
        end_session()
        flash("You have signed out.", "success")
        return redirect(url_for("main.home"), code=303)

    @main.route("/admin")
    def admin_dashboard():
        if not account_mode():
            abort(404)
        accounts = UserAccount.query.filter_by(role="business").order_by(UserAccount.id.desc()).all()
        return render_template("admin_dashboard.html", accounts=accounts)

    @main.route("/admin/accounts/<int:account_id>", methods=["POST"])
    def admin_review_account(account_id):
        if not account_mode():
            abort(404)
        account = db.get_or_404(UserAccount, account_id)
        action = request.form.get("action")
        if account.role != "business" or action not in ("approve", "disable"):
            abort(400)
        if action == "approve":
            if not account.business or not account.business.is_demo:
                abort(400)
            # For this pilot the administrator approves one account per provider.
            existing = UserAccount.query.filter_by(role="business", status="active",
                                                  business_id=account.business_id).first()
            if existing and existing.id != account.id:
                flash("This provider already has an approved account. Disable the old account first.", "error")
                return redirect(url_for("main.admin_dashboard"), code=303)
            account.status = "active"
        else:
            account.status = "disabled"
            AccountSession.query.filter_by(account_id=account.id).delete(synchronize_session=False)
        db.session.commit()
        flash("Business account updated.", "success")
        return redirect(url_for("main.admin_dashboard"), code=303)
