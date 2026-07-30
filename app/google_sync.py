from pathlib import Path

import gspread
from flask import current_app

from app import db
from app.models import Account, OwnerGoogleSheet, TABLES


HEADERS = ["external_id", "login", "password", "email", "status", "note"]


def get_client():
    key_path = Path(current_app.config["GOOGLE_SERVICE_ACCOUNT_FILE"])
    if not key_path.exists():
        raise FileNotFoundError(f"Не найден Google service account: {key_path}")
    return gspread.service_account(filename=str(key_path))


def get_spreadsheet(owner):
    config = OwnerGoogleSheet.query.filter_by(owner=owner).first()
    if not config or not config.spreadsheet_id:
        raise ValueError(f"Для {owner} не указан Spreadsheet ID.")
    return get_client().open_by_key(config.spreadsheet_id)


def import_table(owner, table_name):
    if table_name not in TABLES:
        raise ValueError("Неизвестная таблица.")

    ws = get_spreadsheet(owner).worksheet(table_name)
    records = ws.get_all_records(expected_headers=HEADERS)

    created = updated = 0
    for row in records:
        external_id = str(row.get("external_id", "")).strip() or None
        account = None
        if external_id:
            account = Account.query.filter_by(
                owner=owner,
                table_name=table_name,
                external_id=external_id,
            ).first()

        if account is None:
            account = Account(owner=owner, table_name=table_name)
            db.session.add(account)
            created += 1
        else:
            updated += 1

        account.external_id = external_id
        account.login = str(row.get("login", ""))
        account.password = str(row.get("password", ""))
        account.email = str(row.get("email", ""))
        account.status = str(row.get("status", ""))
        account.note = str(row.get("note", ""))

    db.session.commit()
    return {"created": created, "updated": updated, "rows": len(records)}


def export_table(owner, table_name):
    if table_name not in TABLES:
        raise ValueError("Неизвестная таблица.")

    ws = get_spreadsheet(owner).worksheet(table_name)
    rows = [HEADERS]

    accounts = (
        Account.query.filter_by(owner=owner, table_name=table_name)
        .order_by(Account.id.asc())
        .all()
    )
    for item in accounts:
        rows.append([
            item.external_id or str(item.id),
            item.login,
            item.password,
            item.email,
            item.status,
            item.note,
        ])

    ws.clear()
    ws.update(rows, value_input_option="RAW")
    return {"rows": len(accounts)}
