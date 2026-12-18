import os
import secrets

from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect

db = SQLAlchemy()
csrf = CSRFProtect()


def create_app():

    app = Flask(__name__)

    app.config["SECRET_KEY"] = (
        os.environ.get("SECRET_KEY")
        or secrets.token_hex(32)
    )

    app.config["SQLALCHEMY_DATABASE_URI"] = (
        "sqlite:///dhafra_athar.db"
    )

    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    from datetime import timedelta
    app.config.update(
        ATHAR_LEGACY_DEMO=os.environ.get("ATHAR_LEGACY_DEMO") == "1",
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("ATHAR_HTTPS") == "1",
        PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
    )

    db.init_app(app)
    csrf.init_app(app)

    from app import models
    from app.routes import main

    app.register_blueprint(main)

    with app.app_context():
        db.create_all()

    import click

    @app.cli.command("create-admin")
    @click.option("--email", prompt=True)
    @click.option("--name", prompt=True)
    @click.password_option()
    def create_admin(email, name, password):
        """Create a pilot administrator from the trusted local terminal."""
        from app.services.account_service import create_account, AccountError
        try:
            create_account(email, name, password, "admin")
        except AccountError as exc:
            raise click.ClickException(str(exc))
        click.echo("Administrator account created.")

    return app
