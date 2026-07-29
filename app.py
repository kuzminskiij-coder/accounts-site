import os
from datetime import datetime
from functools import wraps

from dotenv import load_dotenv
from flask import Flask, flash, jsonify, redirect, render_template, request, url_for
from flask_login import (
    LoginManager,
    UserMixin,
    current_user,
    login_required,
    login_user,
    logout_user,
)
from flask_sqlalchemy import SQLAlchemy
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.security import check_password_hash, generate_password_hash

load_dotenv()

app = Flask(__name__)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

secret_key = os.getenv("SECRET_KEY")
if not secret_key:
    raise RuntimeError("Переменная окружения SECRET_KEY не задана.")

# Некоторые PostgreSQL-провайдеры выдают URL со старой схемой postgres://.
database_url = os.getenv("DATABASE_URL", "sqlite:///accounts.db")

if database_url.startswith("postgresql://"):
    database_url = database_url.replace(
        "postgresql://",
        "postgresql+psycopg://",
        1,
    )

app.config["SQLALCHEMY_DATABASE_URI"] = database_url

app.config["SECRET_KEY"] = secret_key
app.config["SQLALCHEMY_DATABASE_URI"] = database_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = os.getenv("SESSION_COOKIE_SECURE", "1") == "1"

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"

OWNERS = ["Stitch", "Jasper", "Ross"]
SERVERS = ["RP2", "RP3", "RP4", "RP5"]


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    login = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="viewer")
    owner = db.Column(db.String(50), nullable=True)
    is_active_flag = db.Column(db.Boolean, default=True)

    @property
    def is_active(self):
        return self.is_active_flag

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class AccountRow(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    owner = db.Column(db.String(50), nullable=False, index=True)
    server = db.Column(db.String(20), nullable=False, index=True)
    account = db.Column(db.String(150), nullable=False)
    money = db.Column(db.String(50), default="")
    donation_coupon = db.Column(db.String(50), default="")
    transport_coupon = db.Column(db.String(50), default="")
    donation = db.Column(db.String(50), default="")
    transport = db.Column(db.String(255), default="")
    row_color = db.Column(db.String(30), default="gray")
    source = db.Column(db.String(30), default="manual")
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    updated_by = db.Column(db.String(80), default="system")

    __table_args__ = (
        db.UniqueConstraint("owner", "server", "account", name="uq_owner_server_account"),
    )


class OwnerGoogleSheet(db.Model):
    """Одна Google-таблица на владельца.

    Один сервисный аккаунт читает три разные таблицы:
    Stitch -> spreadsheet_id №1
    Jasper -> spreadsheet_id №2
    Ross   -> spreadsheet_id №3

    В каждой таблице ожидаются листы RP2, RP3, RP4, RP5.
    """

    id = db.Column(db.Integer, primary_key=True)
    owner = db.Column(db.String(50), unique=True, nullable=False)
    spreadsheet_id = db.Column(db.String(255), nullable=False)


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


def role_required(*roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated or current_user.role not in roles:
                flash("Недостаточно прав.", "danger")
                return redirect(url_for("dashboard"))
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def can_access(owner):
    return current_user.role in ("admin", "operator") or current_user.owner == owner


def can_edit(owner):
    return current_user.role in ("admin", "operator") or (
        current_user.role == "user" and current_user.owner == owner
    )


@app.context_processor
def inject_navigation():
    if not current_user.is_authenticated:
        return {}
    visible_owners = OWNERS if current_user.role in ("admin", "operator") else [current_user.owner]
    return {"nav_owners": [o for o in visible_owners if o], "nav_servers": SERVERS}


@app.route("/health")
def health():
    return jsonify({"ok": True}), 200


@app.route("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        login_value = request.form.get("login", "").strip()
        password = request.form.get("password", "")
        user = User.query.filter_by(login=login_value).first()
        if user and user.check_password(password) and user.is_active:
            login_user(user)
            return redirect(url_for("dashboard"))
        flash("Неверный логин или пароль.", "danger")
    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    visible_owners = OWNERS if current_user.role in ("admin", "operator") else [current_user.owner]
    return render_template("dashboard.html", owners=visible_owners, servers=SERVERS)


@app.route("/table/<owner>/<server>")
@login_required
def table(owner, server):
    if owner not in OWNERS or server not in SERVERS or not can_access(owner):
        flash("Нет доступа к таблице.", "danger")
        return redirect(url_for("dashboard"))

    rows = AccountRow.query.filter_by(owner=owner, server=server).order_by(AccountRow.id).all()
    return render_template(
        "table.html",
        owner=owner,
        server=server,
        rows=rows,
        editable=can_edit(owner),
        can_sync=current_user.role in ("admin", "operator"),
    )


@app.route("/row/add/<owner>/<server>", methods=["POST"])
@login_required
def add_row(owner, server):
    if owner not in OWNERS or server not in SERVERS or not can_edit(owner):
        return jsonify({"ok": False, "error": "forbidden"}), 403

    account = request.form.get("account", "").strip()
    if not account:
        flash("Укажите название аккаунта.", "danger")
        return redirect(url_for("table", owner=owner, server=server))

    existing = AccountRow.query.filter_by(owner=owner, server=server, account=account).first()
    if existing:
        flash("Такой аккаунт уже существует.", "danger")
        return redirect(url_for("table", owner=owner, server=server))

    row = AccountRow(
        owner=owner,
        server=server,
        account=account,
        money=request.form.get("money", ""),
        donation_coupon=request.form.get("donation_coupon", ""),
        transport_coupon=request.form.get("transport_coupon", ""),
        donation=request.form.get("donation", ""),
        transport=request.form.get("transport", ""),
        row_color=request.form.get("row_color", "gray"),
        source="manual",
        updated_by=current_user.login,
    )
    db.session.add(row)
    db.session.commit()
    flash("Строка добавлена.", "success")
    return redirect(url_for("table", owner=owner, server=server))


@app.route("/row/<int:row_id>/update", methods=["POST"])
@login_required
def update_row(row_id):
    row = db.session.get(AccountRow, row_id)
    if not row or not can_edit(row.owner):
        return jsonify({"ok": False, "error": "forbidden"}), 403

    for field in [
        "account",
        "money",
        "donation_coupon",
        "transport_coupon",
        "donation",
        "transport",
        "row_color",
    ]:
        if field in request.form:
            setattr(row, field, request.form.get(field, "").strip())

    row.source = "manual"
    row.updated_by = current_user.login
    row.updated_at = datetime.utcnow()
    db.session.commit()
    flash("Изменения сохранены.", "success")
    return redirect(url_for("table", owner=row.owner, server=row.server))


@app.route("/row/<int:row_id>/delete", methods=["POST"])
@login_required
def delete_row(row_id):
    row = db.session.get(AccountRow, row_id)
    if not row or not can_edit(row.owner):
        return jsonify({"ok": False, "error": "forbidden"}), 403

    owner, server = row.owner, row.server
    db.session.delete(row)
    db.session.commit()
    flash("Строка удалена.", "success")
    return redirect(url_for("table", owner=owner, server=server))


@app.route("/sync/<owner>/<server>", methods=["POST"])
@login_required
@role_required("admin", "operator")
def sync(owner, server):
    if owner not in OWNERS or server not in SERVERS:
        flash("Неизвестная таблица.", "danger")
        return redirect(url_for("dashboard"))

    try:
        result = sync_google_sheet(owner, server)
        flash(
            f"Синхронизация завершена. Добавлено: {result['added']}, "
            f"обновлено: {result['updated']}, пропущено: {result['skipped']}.",
            "success",
        )
    except Exception as exc:
        db.session.rollback()
        flash(f"Ошибка синхронизации: {exc}", "danger")

    return redirect(url_for("table", owner=owner, server=server))


def sync_google_sheet(owner, server):
    """Загружает один лист из Google Таблицы выбранного владельца.

    Используется один service-account.json для всех владельцев. Различается
    только spreadsheet_id, который хранится в OwnerGoogleSheet.
    Название листа равно server: RP2, RP3, RP4 или RP5.
    """
    import gspread
    from google.oauth2.service_account import Credentials
    from gspread.exceptions import SpreadsheetNotFound, WorksheetNotFound

    owner_config = OwnerGoogleSheet.query.filter_by(owner=owner).first()
    if not owner_config:
        raise RuntimeError(f"Google-таблица для {owner} не настроена в админке.")

    service_file = os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE", "/etc/secrets/service-account.json")
    if not os.path.isfile(service_file):
        raise RuntimeError(
            f"Не найден файл сервисного аккаунта: {service_file}. "
            "Положите JSON-ключ в папку проекта."
        )

    scopes = ["https://www.googleapis.com/auth/spreadsheets.readonly"]
    credentials = Credentials.from_service_account_file(service_file, scopes=scopes)
    client = gspread.authorize(credentials)

    try:
        spreadsheet = client.open_by_key(owner_config.spreadsheet_id)
    except SpreadsheetNotFound as exc:
        raise RuntimeError(
            f"Таблица {owner} не найдена или сервисному аккаунту не выдан доступ."
        ) from exc

    try:
        worksheet = spreadsheet.worksheet(server)
    except WorksheetNotFound as exc:
        raise RuntimeError(
            f"В Google-таблице {owner} отсутствует лист с названием {server}."
        ) from exc

    values = worksheet.get_all_values()
    if not values:
        return {"added": 0, "updated": 0, "skipped": 0}

    # Ожидаемый порядок колонок:
    # Аккаунт | Деньги | Купон на донат | Купон на донат транспорт | Донат | Транспорт
    data_rows = values[1:]  # первая строка — заголовки
    added = 0
    updated = 0
    skipped = 0

    for raw in data_rows:
        normalized = list(raw[:6])
        normalized += [""] * (6 - len(normalized))

        account = normalized[0].strip()
        if not account:
            skipped += 1
            continue

        payload = {
            "money": normalized[1].strip(),
            "donation_coupon": normalized[2].strip(),
            "transport_coupon": normalized[3].strip(),
            "donation": normalized[4].strip(),
            "transport": normalized[5].strip(),
        }

        row = AccountRow.query.filter_by(
            owner=owner,
            server=server,
            account=account,
        ).first()

        if row:
            for key, value in payload.items():
                setattr(row, key, value)
            row.source = "google"
            row.updated_by = current_user.login
            row.updated_at = datetime.utcnow()
            updated += 1
        else:
            db.session.add(
                AccountRow(
                    owner=owner,
                    server=server,
                    account=account,
                    source="google",
                    updated_by=current_user.login,
                    **payload,
                )
            )
            added += 1

    db.session.commit()
    return {"added": added, "updated": updated, "skipped": skipped}


@app.route("/admin/users", methods=["GET", "POST"])
@login_required
@role_required("admin")
def admin_users():
    if request.method == "POST":
        login_value = request.form.get("login", "").strip()
        password = request.form.get("password", "")
        role = request.form.get("role", "viewer")
        owner = request.form.get("owner") or None

        if not login_value or not password:
            flash("Логин и пароль обязательны.", "danger")
        elif role not in ("admin", "operator", "user", "viewer"):
            flash("Неизвестная роль.", "danger")
        elif owner and owner not in OWNERS:
            flash("Неизвестный владелец.", "danger")
        elif User.query.filter_by(login=login_value).first():
            flash("Пользователь уже существует.", "danger")
        else:
            user = User(login=login_value, role=role, owner=owner)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            flash("Пользователь создан.", "success")

    users = User.query.order_by(User.id).all()
    return render_template("admin_users.html", users=users, owners=OWNERS)


@app.route("/admin/sync", methods=["GET", "POST"])
@login_required
@role_required("admin")
def admin_sync():
    if request.method == "POST":
        owner = request.form.get("owner", "").strip()
        spreadsheet_id = request.form.get("spreadsheet_id", "").strip()

        if owner not in OWNERS:
            flash("Неизвестный владелец.", "danger")
        elif not spreadsheet_id:
            flash("Укажите Spreadsheet ID.", "danger")
        else:
            config = OwnerGoogleSheet.query.filter_by(owner=owner).first()
            if not config:
                config = OwnerGoogleSheet(owner=owner, spreadsheet_id=spreadsheet_id)
                db.session.add(config)
            else:
                config.spreadsheet_id = spreadsheet_id

            db.session.commit()
            flash(f"Google-таблица для {owner} сохранена.", "success")

    configs_by_owner = {
        item.owner: item for item in OwnerGoogleSheet.query.order_by(OwnerGoogleSheet.owner).all()
    }
    return render_template(
        "admin_sync.html",
        owners=OWNERS,
        servers=SERVERS,
        configs_by_owner=configs_by_owner,
    )


@app.cli.command("init-db")
def init_db():
    db.create_all()
    if not User.query.filter_by(login="admin").first():
        user = User(login="admin", role="admin")
        user.set_password("admin123")
        db.session.add(user)
        db.session.commit()
        print("Создан пользователь admin / admin123")
    print("База данных готова.")


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=False)
