"""Visitor companion and administrator-published announcements."""
from datetime import timedelta
from flask import abort, flash, redirect, render_template, request, session, url_for
from app import db
from app.models import Festival, FestivalAnnouncement
from app.services.account_service import account_mode, visitor_id, current_account
from app.services.companion_service import (
    active_announcements, announcement_card, companion_for_request,
    mark_current_read, now_uae, publish_announcement,
)


def register_companion_routes(main):
    @main.route("/today")
    def visitor_today():
        if not account_mode():
            abort(404)
        account_id = visitor_id()
        if not account_id:
            abort(403)
        return render_template("visitor_today.html", companion=companion_for_request(account_id))

    @main.route("/notifications")
    def visitor_notifications():
        if not account_mode():
            abort(404)
        account_id = visitor_id()
        if not account_id:
            abort(403)
        return render_template("visitor_notifications.html", companion=companion_for_request(account_id))

    @main.route("/notifications/read", methods=["POST"])
    def notification_read():
        if not account_mode():
            abort(404)
        account_id = visitor_id()
        if not account_id:
            abort(403)
        action = request.form.get("action")
        if action not in ("all", "one"):
            abort(400)
        key = request.form.get("key", "") if action == "one" else None
        try:
            mark_current_read(account_id, key, origin_id=session.get("visitor_source_id"))
        except ValueError:
            flash("This alert is no longer available. The list has been refreshed.", "info")
        return redirect(url_for("main.visitor_notifications"), code=303)

    @main.route("/announcements")
    def festival_announcements():
        if not account_mode():
            abort(404)
        announcements = active_announcements()
        festival_id = request.args.get("festival", type=int)
        if festival_id:
            announcements = [a for a in announcements if a["festival_id"] in (festival_id, None)]
        return render_template("festival_announcements.html", announcements=announcements)

    @main.route("/admin/announcements", methods=["GET", "POST"])
    def admin_announcements():
        if not account_mode():
            abort(404)
        account = current_account()
        if not account or account.role != "admin":
            abort(403)
        error = None
        if request.method == "POST":
            try:
                raw_festival = request.form.get("festival_id", "")
                festival_id = int(raw_festival) if raw_festival else None
                publish_announcement(account.id, request.form.get("title", ""),
                                     request.form.get("message", ""), festival_id,
                                     request.form.get("starts", ""), request.form.get("ends", ""))
                flash("Demonstration announcement saved.", "success")
                return redirect(url_for("main.admin_announcements"), code=303)
            except ValueError as exc:
                error = str(exc)
        now = now_uae()
        rows = FestivalAnnouncement.query.order_by(FestivalAnnouncement.id.desc()).all()
        return render_template("admin_announcements.html", error=error,
            announcements=[announcement_card(row, now) for row in rows],
            festivals=Festival.query.filter_by(is_demo=True).order_by(Festival.name).all(),
            starts=now.strftime("%Y-%m-%dT%H:%M"),
            ends=(now + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M")), (400 if error else 200)

    @main.route("/admin/announcements/<int:announcement_id>/withdraw", methods=["POST"])
    def admin_withdraw_announcement(announcement_id):
        if not account_mode():
            abort(404)
        account = current_account()
        if not account or account.role != "admin":
            abort(403)
        item = db.get_or_404(FestivalAnnouncement, announcement_id)
        item.withdrawn = True
        db.session.commit()
        flash("Announcement withdrawn.", "success")
        return redirect(url_for("main.admin_announcements"), code=303)
