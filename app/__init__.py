import os
from typing import Optional, Dict, Any

from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from authlib.integrations.flask_client import OAuth

db = SQLAlchemy()
migrate = Migrate()
oauth = OAuth()
BASE_DIR = os.path.abspath(os.path.dirname(__file__))


def _load_local_env_file(filename: str) -> None:
    path = os.path.join(os.path.dirname(BASE_DIR), filename)
    if not os.path.exists(path):
        return

    with open(path, "r", encoding="utf-8") as env_file:
        for raw_line in env_file:
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip("'\"")
            if key and key not in os.environ:
                os.environ[key] = value


def create_app(config: Optional[Dict[str, Any]] = None):
    _load_local_env_file(".env")
    _load_local_env_file(".flaskenv")

    app = Flask(
        __name__,
        template_folder=os.path.join(BASE_DIR, "templates"),
        static_folder=os.path.join(BASE_DIR, "static"),
        static_url_path="/static",
    )

    default_config = {
        "SQLALCHEMY_DATABASE_URI": os.getenv("DATABASE_URL", "postgresql://postgres:123456@localhost/ecommerce"),
        "SQLALCHEMY_TRACK_MODIFICATIONS": False,
        "SECRET_KEY": os.getenv("SECRET_KEY", "dev-secret-key"),
        "SECURITY_PASSWORD_SALT": os.getenv("SECURITY_PASSWORD_SALT", "change-me"),
        "GOOGLE_CLIENT_ID": os.getenv("GOOGLE_CLIENT_ID", ""),
        "GOOGLE_CLIENT_SECRET": os.getenv("GOOGLE_CLIENT_SECRET", ""),
        "MAIL_SERVER": os.getenv("MAIL_SERVER", ""),
        "MAIL_PORT": int(os.getenv("MAIL_PORT", "587")),
        "MAIL_USE_TLS": os.getenv("MAIL_USE_TLS", "true").lower() == "true",
        "MAIL_USE_SSL": os.getenv("MAIL_USE_SSL", "false").lower() == "true",
        "MAIL_USERNAME": os.getenv("MAIL_USERNAME", ""),
        "MAIL_PASSWORD": os.getenv("MAIL_PASSWORD", ""),
        "MAIL_DEFAULT_SENDER": os.getenv("MAIL_DEFAULT_SENDER", ""),
    }
    app.config.update(default_config)
    if config:
        app.config.update(config)

    # init extensions
    db.init_app(app)
    migrate.init_app(app, db)
    oauth.init_app(app)
    oauth.register(
        name="google",
        client_id=app.config.get("GOOGLE_CLIENT_ID"),
        client_secret=app.config.get("GOOGLE_CLIENT_SECRET"),
        server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
        client_kwargs={"scope": "openid email profile"},
    )

    from app.routes import register_blueprints
    register_blueprints(app)

    return app
