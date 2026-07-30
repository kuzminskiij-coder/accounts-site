from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app import db
from app.forms import AccountForm
from app.google_sync import export_table, import_table
from app.models import Account, OWNERS, TABLES

bp = Blueprint("main", __name__)


def validate_owner_table(owner, table_name):
    if owner not in OWNERS or table_name not in TABLES:
        abort(404)


@bp.get("/")
@login_required
def index():
    return redirect(url_for("main.table", owner=OWNERS[0], table_name=TABLES[0]))


@bp.get("/tables/<owner>/<table_name>")
@login_required
def table(owner, table_name):
    validate_owner_table(owner, table_name)
    query = Account.query.filter_by(owner=owner, table_name=table_name)

    search = request.args.get("q", "").strip()
    if search:
        pattern = f"%{search}%"
        query = query.filter(
            db.or_(
                Account.login.ilike(pattern),
                Account.email.ilike(pattern),
                Account.status.ilike(pattern),
                Account.note.ilike(pattern),
            )
        )

    accounts = query.order_by(Account.id.desc()).all()
    return render_template(
        "main/table.html",
        owner=owner,
        table_name=table_name,
        accounts=accounts,
        owners=OWNERS,
        tables=TABLES,
        search=search,
    )


@bp.route("/tables/<owner>/<table_name>/new", methods=["GET", "POST"])
@login_required
def create_account(owner, table_name):
    validate_owner_table(owner, table_name)
    if not current_user.can_edit():
        abort(403)

    form = AccountForm()
    if form.validate_on_submit():
        item = Account(owner=owner, table_name=table_name)
        form.populate_obj(item)
        db.session.add(item)
        db.session.commit()
        flash("Запись создана.", "success")
        return redirect(url_for("main.table", owner=owner, table_name=table_name))

    return render_template("main/account_form.html", form=form, title="Новая запись")


@bp.route("/accounts/<int:account_id>/edit", methods=["GET", "POST"])
@login_required
def edit_account(account_id):
    if not current_user.can_edit():
        abort(403)

    item = db.get_or_404(Account, account_id)
    form = AccountForm(obj=item)
    if form.validate_on_submit():
        form.populate_obj(item)
        db.session.commit()
        flash("Запись обновлена.", "success")
        return redirect(url_for("main.table", owner=item.owner, table_name=item.table_name))

    return render_template("main/account_form.html", form=form, title="Редактирование")


@bp.post("/accounts/<int:account_id>/delete")
@login_required
def delete_account(account_id):
    if not current_user.can_edit():
        abort(403)

    item = db.get_or_404(Account, account_id)
    owner, table_name = item.owner, item.table_name
    db.session.delete(item)
    db.session.commit()
    flash("Запись удалена.", "success")
    return redirect(url_for("main.table", owner=owner, table_name=table_name))


@bp.post("/tables/<owner>/<table_name>/sync/import")
@login_required
def sync_import(owner, table_name):
    validate_owner_table(owner, table_name)
    if not current_user.can_edit():
        abort(403)
    try:
        result = import_table(owner, table_name)
        flash(f"Импорт завершён: {result['rows']} строк.", "success")
    except Exception as exc:
        current_app.logger.exception("Google import failed")
        flash(f"Ошибка импорта: {exc}", "danger")
    return redirect(url_for("main.table", owner=owner, table_name=table_name))


@bp.post("/tables/<owner>/<table_name>/sync/export")
@login_required
def sync_export(owner, table_name):
    validate_owner_table(owner, table_name)
    if not current_user.can_edit():
        abort(403)
    try:
        result = export_table(owner, table_name)
        flash(f"Экспорт завершён: {result['rows']} строк.", "success")
    except Exception as exc:
        current_app.logger.exception("Google export failed")
        flash(f"Ошибка экспорта: {exc}", "danger")
    return redirect(url_for("main.table", owner=owner, table_name=table_name))


from flask import current_app
