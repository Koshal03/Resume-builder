"""All parent deletions are enforced by SQLite, including bulk deletes."""

import secrets
import sqlite3
from datetime import datetime, timezone

from flask_login import UserMixin, current_user
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import event
from sqlalchemy.engine import Engine
from werkzeug.security import check_password_hash, generate_password_hash

db = SQLAlchemy()


def now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


@event.listens_for(Engine, "connect")
def sqlite_setup(connection, record):
    if isinstance(connection, sqlite3.Connection):
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute("PRAGMA busy_timeout=8000")
        connection.execute("PRAGMA secure_delete=ON")


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    token = db.Column(db.String(64), nullable=False, unique=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(180), nullable=False, unique=True)
    password_hash = db.Column(db.String(256), nullable=False)
    default_template = db.Column(db.String(32), default="Modern", nullable=False)
    prefill = db.Column(db.Boolean, default=True, nullable=False)
    show_activity = db.Column(db.Boolean, default=True, nullable=False)

    def set_password(self, password):
        if not 10 <= len(password) <= 256:
            raise ValueError("Use a password of 10 to 256 characters.")
        self.password_hash = generate_password_hash(password, method="scrypt")
        self.token = secrets.token_urlsafe(32)

    def check(self, password):
        return check_password_hash(self.password_hash, password)

    def get_id(self):
        return self.token


class Owned:
    __table_args__ = {"sqlite_autoincrement": True}
    id = db.Column(db.Integer, primary_key=True)
    owner_id = db.Column(
        db.Integer, db.ForeignKey("user.id", ondelete="CASCADE"), nullable=False, index=True
    )
    updated = db.Column(db.DateTime, nullable=False, default=now, onupdate=now)

    @classmethod
    def mine(cls):
        return cls.query.filter_by(owner_id=current_user.id).order_by(
            cls.updated.desc(), cls.id.desc()
        )

    @classmethod
    def get(cls, ident):
        return cls.mine().filter_by(id=ident).first_or_404()


class Resume(Owned, db.Model):
    name = db.Column(db.String(130), nullable=False)
    content = db.Column(db.JSON, nullable=False)
    revision = db.Column(db.Integer, nullable=False, default=1)
    __mapper_args__ = {"version_id_col": revision}


class Snapshot(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    resume_id = db.Column(
        db.Integer, db.ForeignKey("resume.id", ondelete="CASCADE"), nullable=False, index=True
    )
    label = db.Column(db.String(140), nullable=False)
    content = db.Column(db.JSON, nullable=False)
    created = db.Column(db.DateTime, default=now, nullable=False)


class Review(Owned, db.Model):
    kind = db.Column(db.String(12), nullable=False)
    name = db.Column(db.String(180), nullable=False)
    source = db.Column(db.String(180), nullable=False)
    description = db.Column(db.Text, default="", nullable=False)
    result = db.Column(db.JSON, nullable=False)

    @classmethod
    def recent(cls, kind):
        return cls.mine().filter_by(kind=kind)


class Letter(Owned, db.Model):
    company = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(120), nullable=False)
    manager = db.Column(db.String(120), default="", nullable=False)
    template = db.Column(db.String(32), nullable=False)
    contact = db.Column(db.JSON, nullable=False)
    body = db.Column(db.Text, nullable=False)


class Activity(Owned, db.Model):
    action = db.Column(db.String(100), nullable=False)
    name = db.Column(db.String(180), nullable=False)


def record(action, name):
    db.session.add(Activity(owner_id=current_user.id, action=action, name=name))


def clear_workspace():
    for model in (Resume, Review, Letter, Activity):
        model.query.filter_by(owner_id=current_user.id).delete(synchronize_session=False)
