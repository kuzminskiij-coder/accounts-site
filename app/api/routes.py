import hmac

from flask import Blueprint, current_app, jsonify, request

from app import csrf, db
from app.models import Account, OWNERS, TABLES

bp = Blueprint("api", __name__)


def authorized():
    expected = current_app.config.get("IMPORT_API_TOKEN", "")
    supplied = request.headers.get("Authorization", "")
    if supplied.startswith("Bearer "):
        supplied = supplied[7:]
    return bool(expected) and hmac.compare_digest(supplied, expected)


@bp.post("/import")
@csrf.exempt
def import_records():
    if not authorized():
        return jsonify({"error": "unauthorized"}), 401

    payload = request.get_json(silent=True) or {}
    owner = payload.get("owner")
    table_name = payload.get("table")
    records = payload.get("records", [])

    if owner not in OWNERS or table_name not in TABLES or not isinstance(records, list):
        return jsonify({"error": "invalid payload"}), 400

    created = updated = 0
    for row in records:
        external_id = str(row.get("external_id", "")).strip() or None
        item = None
        if external_id:
            item = Account.query.filter_by(
                owner=owner,
                table_name=table_name,
                external_id=external_id,
            ).first()

        if item is None:
            item = Account(owner=owner, table_name=table_name)
            db.session.add(item)
            created += 1
        else:
            updated += 1

        item.external_id = external_id
        item.login = str(row.get("login", ""))
        item.password = str(row.get("password", ""))
        item.email = str(row.get("email", ""))
        item.status = str(row.get("status", ""))
        item.note = str(row.get("note", ""))

    db.session.commit()
    return jsonify({"created": created, "updated": updated})
