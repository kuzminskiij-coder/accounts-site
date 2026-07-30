from pathlib import Path

from flask import Flask
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect

from config import Config

db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()
csrf = CSRFProtect()


def create_app(config_class=Config):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    Path(app.config["GOOGLE_SERVICE_ACCOUNT_FILE"]).parent.mkdir(parents=True, exist_ok=True)

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)

    login_manager.login_view = "auth.login"
    login_manager.login_message = "Войдите в систему."
    login_manager.login_message_category = "warning"

    from app.models import User

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    from app.auth.routes import bp as auth_bp
    from app.main.routes import bp as main_bp
    from app.admin.routes import bp as admin_bp
    from app.api.routes import bp as api_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(api_bp, url_prefix="/api")

    register_commands(app)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    return app


def register_commands(app):
    import click
    from werkzeug.security import generate_password_hash

    from app.models import User

    @app.cli.command("init-db")
    def init_db():
        db.create_all()
        click.echo("Таблицы базы данных созданы.")

    @app.cli.command("create-admin")
    @click.option("--username", prompt=True)
    @click.option("--password", prompt=True, hide_input=True, confirmation_prompt=True)
    def create_admin(username, password):
        db.create_all()
        username = username.strip()
        if User.query.filter_by(username=username).first():
            raise click.ClickException("Пользователь уже существует.")
        user = User(
            username=username,
            password_hash=generate_password_hash(password),
            role="admin",
            is_active_user=True,
        )
        db.session.add(user)
        db.session.commit()
        click.echo("Администратор создан.")
