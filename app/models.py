from datetime import datetime, timezone

from flask_login import UserMixin

from app import db

OWNERS = ("Stitch", "Jasper", "Ross")
TABLES = ("RP2", "RP3", "RP4", "RP5")
ROLES = ("admin", "operator", "user")


def utcnow():
    return datetime.now(timezone.utc)


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="user")
    is_active_user = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    @property
    def is_active(self):
        return self.is_active_user

    def can_edit(self):
        return self.role in {"admin", "operator"}

    def is_admin(self):
        return self.role == "admin"


class Account(db.Model):
    __tablename__ = "accounts"
    __table_args__ = (
        db.Index("ix_accounts_owner_table", "owner", "table_name"),
    )

    id = db.Column(db.Integer, primary_key=True)
    owner = db.Column(db.String(50), nullable=False)
    table_name = db.Column(db.String(10), nullable=False)
    login = db.Column(db.String(255), nullable=False, default="")
    password = db.Column(db.String(255), nullable=False, default="")
    email = db.Column(db.String(255), nullable=False, default="")
    status = db.Column(db.String(100), nullable=False, default="")
    note = db.Column(db.Text, nullable=False, default="")
    external_id = db.Column(db.String(255), nullable=True, index=True)
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        onupdate=utcnow,
    )
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)


class OwnerGoogleSheet(db.Model):
    __tablename__ = "owner_google_sheets"

    id = db.Column(db.Integer, primary_key=True)
    owner = db.Column(db.String(50), unique=True, nullable=False)
    spreadsheet_id = db.Column(db.String(255), nullable=False, default="")
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        onupdate=utcnow,
    )
