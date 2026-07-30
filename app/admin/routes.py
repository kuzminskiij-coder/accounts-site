from flask import Blueprint, flash, redirect, render_template, url_for
from flask_login import login_required
from werkzeug.security import generate_password_hash

from app import db
from app.decorators import roles_required
from app.forms import SheetForm, UserForm
from app.models import OWNERS, OwnerGoogleSheet, User

bp = Blueprint("admin", __name__)


@bp.get("/")
@login_required
@roles_required("admin")
def index():
    return redirect(url_for("admin.users"))


@bp.route("/users", methods=["GET"])
@login_required
@roles_required("admin")
def users():
    return render_template("admin/users.html", users=User.query.order_by(User.username).all())


@bp.route("/users/new", methods=["GET", "POST"])
@login_required
@roles_required("admin")
def create_user():
    form = UserForm()
    if form.validate_on_submit():
        if User.query.filter_by(username=form.username.data.strip()).first():
            flash("Такой логин уже существует.", "danger")
        elif not form.password.data:
            flash("Для нового пользователя нужен пароль.", "danger")
        else:
            user = User(
                username=form.username.data.strip(),
                password_hash=generate_password_hash(form.password.data),
                role=form.role.data,
                is_active_user=form.is_active_user.data,
            )
            db.session.add(user)
            db.session.commit()
            flash("Пользователь создан.", "success")
            return redirect(url_for("admin.users"))
    return render_template("admin/user_form.html", form=form, title="Новый пользователь")


@bp.route("/users/<int:user_id>/edit", methods=["GET", "POST"])
@login_required
@roles_required("admin")
def edit_user(user_id):
    user = db.get_or_404(User, user_id)
    form = UserForm(obj=user)
    if form.validate_on_submit():
        duplicate = User.query.filter(
            User.username == form.username.data.strip(),
            User.id != user.id,
        ).first()
        if duplicate:
            flash("Такой логин уже существует.", "danger")
        else:
            user.username = form.username.data.strip()
            user.role = form.role.data
            user.is_active_user = form.is_active_user.data
            if form.password.data:
                user.password_hash = generate_password_hash(form.password.data)
            db.session.commit()
            flash("Пользователь обновлён.", "success")
            return redirect(url_for("admin.users"))
    return render_template("admin/user_form.html", form=form, title="Редактирование пользователя")


@bp.route("/sheets/<owner>", methods=["GET", "POST"])
@login_required
@roles_required("admin")
def sheet(owner):
    if owner not in OWNERS:
        return "Not found", 404

    config = OwnerGoogleSheet.query.filter_by(owner=owner).first()
    if config is None:
        config = OwnerGoogleSheet(owner=owner, spreadsheet_id="")
        db.session.add(config)
        db.session.commit()

    form = SheetForm(obj=config)
    if form.validate_on_submit():
        config.spreadsheet_id = form.spreadsheet_id.data.strip()
        db.session.commit()
        flash("Spreadsheet ID сохранён.", "success")
        return redirect(url_for("admin.sheet", owner=owner))

    return render_template("admin/sheet.html", form=form, owner=owner, owners=OWNERS)
