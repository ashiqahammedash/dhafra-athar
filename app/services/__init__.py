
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

    # Initialize database
    db.init_app(app)

    # Initialize CSRF protection
    csrf.init_app(app)

    from app import models
    from app.routes import main

    app.register_blueprint(main)

    with app.app_context():
        db.create_all()

    return app
