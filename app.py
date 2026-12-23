"""Local Flask application factory. Run with python app.py."""

import os
import secrets
from datetime import timedelta
from pathlib import Path

from flask import Flask, abort, jsonify, redirect, render_template, request, url_for
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect
from sqlalchemy.orm.exc import StaleDataError
from werkzeug.exceptions import HTTPException

from models import User, db
from routes import blueprints
from services.builder import STYLES, completion
from services.parser import MAX_BYTES


def local_key(folder):
    key = folder / "session.key"
    if not key.exists():
        try:
            with key.open("xb") as stream:
                stream.write(secrets.token_bytes(32))
            key.chmod(0o600)
        except FileExistsError:
            pass
    return key.read_bytes()


def create_app(config=None):
    app = Flask(__name__)
    folder = Path(app.instance_path)
    app.config.update(
        SQLALCHEMY_DATABASE_URI="sqlite:///workspace.db",
        MAX_CONTENT_LENGTH=MAX_BYTES + 256 * 1024,
        MAX_FORM_MEMORY_SIZE=256 * 1024,
        SESSION_COOKIE_NAME="resume_builder",
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_HTTPONLY=True,
        PERMANENT_SESSION_LIFETIME=timedelta(hours=12),
        WTF_CSRF_TIME_LIMIT=None,
        JOB_MATCHER_ENABLED=False,
    )
    app.config.update(config or {})
    if not app.config.get("SECRET_KEY"):
        folder.mkdir(exist_ok=True, parents=True)
        app.config["SECRET_KEY"] = os.getenv("RESUME_BUILDER_SECRET") or local_key(folder)
    db.init_app(app)
    CSRFProtect(app)
    login = LoginManager(app)
    login.session_protection = "strong"

    @login.user_loader
    def load_user(token):
        return User.query.filter_by(token=token).first()

    @login.unauthorized_handler
    def denied():
        if request.is_json or request.headers.get("Accept") == "application/json":
            abort(401, "Sign in again before continuing.")
        return redirect(url_for("account.login"))

    for blueprint in blueprints:
        app.register_blueprint(blueprint)
    app.jinja_env.globals.update(styles=STYLES, completion=completion)

    @app.after_request
    def headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' 'unsafe-inline'; object-src 'none'; "
            "base-uri 'self'; form-action 'self'; frame-ancestors 'none'"
        )
        if request.endpoint != "static":
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.errorhandler(ValueError)
    @app.errorhandler(StaleDataError)
    @app.errorhandler(HTTPException)
    def problem(error):
        if isinstance(error, StaleDataError):
            db.session.rollback()
            code, message = 409, "The document has changed. Reload to see its latest version."
        elif isinstance(error, HTTPException):
            code, message = error.code, error.description
        else:
            code, message = 400, str(error)
        if code == 413:
            message = "File too large. Choose a resume up to 5 MB."
        if request.is_json or request.headers.get("Accept") == "application/json":
            return jsonify(error=message), code
        return render_template("error.html", message=message, code=code), code

    with app.app_context():
        db.create_all()
    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=int(os.getenv("PORT", "5000")), debug=False)