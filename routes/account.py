import json
import re

from flask import (
    Blueprint,
    Response,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy.exc import IntegrityError

from models import (
    Activity,
    Letter,
    Resume,
    Review,
    Snapshot,
    User,
    clear_workspace,
    db,
)
from services.builder import STYLES, completion

from .common import field

account = Blueprint("account", __name__)


def email_value():
    email = field("email", 180).casefold()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise ValueError("Enter a valid email address.")
    return email


def sign_in(user):
    session.clear()
    session.permanent = True
    login_user(user)


@account.route("/register", endpoint="register", methods=["GET", "POST"])
@account.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("account.dashboard"))
    signup = request.path.endswith("/register")
    error = None
    if request.method == "POST":
        try:
            email = email_value()
            password = request.form.get("password", "")
            if signup:
                user = User(name=field("name", 100), email=email)
                user.set_password(password)
                db.session.add(user)
                db.session.commit()
            else:
                user = User.query.filter_by(email=email).first()
                if not user or not user.check(password):
                    raise ValueError("Email or password is incorrect.")
            sign_in(user)
            return redirect(url_for("account.dashboard"))
        except IntegrityError:
            db.session.rollback()
            error = "This email is registered. Sign in instead."
        except ValueError as exc:
            error = str(exc)
    return render_template("auth.html", signup=signup, error=error), 400 if error else 200


@account.post("/logout")
@login_required
def logout():
    logout_user()
    session.clear()
    return redirect(url_for("account.login"))


@account.get("/")
@login_required
def dashboard():
    docs = Resume.mine().all()
    progress = round(sum(completion(r.content) for r in docs) / len(docs)) if docs else 0
    return render_template(
        "dashboard.html",
        docs=docs,
        progress=progress,
        ats=Review.recent("ats").limit(3).all(),
        jobs=Review.recent("jobs").limit(3).all(),
        activity=Activity.mine().limit(6).all(),
    )


def verify():
    if not current_user.check(request.form.get("current_password", "")):
        raise ValueError("The current password is incorrect.")


@account.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    if request.method == "GET":
        return render_template("settings.html")
    action = field("action")
    if action == "profile":
        email = email_value()
        if email != current_user.email:
            verify()
        if User.query.filter(User.email == email, User.id != current_user.id).first():
            raise ValueError("That email address is already in use.")
        current_user.name, current_user.email = field("name", 100), email
    elif action == "preferences":
        template = field("template")
        if template not in STYLES:
            raise ValueError("Unknown template.")
        current_user.default_template = template
        current_user.prefill = "prefill" in request.form
        current_user.show_activity = "show_activity" in request.form
    elif action == "password":
        verify()
        current_user.set_password(request.form.get("password", ""))
        db.session.commit()
        sign_in(current_user._get_current_object())
    elif action in ("clear", "delete"):
        verify()
        if request.form.get("confirm") != action.upper():
            raise ValueError("Type the confirmation word exactly.")
        if action == "delete":
            db.session.delete(current_user._get_current_object())
            db.session.commit()
            return logout()
        clear_workspace()
    else:
        raise ValueError("Unknown action.")
    db.session.commit()
    flash("Workspace cleared." if action == "clear" else "Settings updated.")
    return redirect(url_for("account.settings"))


@account.post("/settings/export")
@login_required
def export_data():
    verify()

    def fields(row):
        return {
            c.name: getattr(row, c.name)
            for c in row.__table__.columns
            if c.name not in ("password_hash", "token", "owner_id")
        }

    data = {"profile": fields(current_user)}
    for model in (Resume, Review, Letter, Activity):
        data[model.__tablename__] = [fields(row) for row in model.mine()]
    versions = Snapshot.query.join(Resume).filter(Resume.owner_id == current_user.id)
    data["snapshots"] = [fields(row) for row in versions]
    return Response(
        json.dumps(data, default=str, indent=2, ensure_ascii=False),
        mimetype="application/json",
        headers={"Content-Disposition": "attachment; filename=Resume-Builder-data.json"},
    )