import os
import logging
from logging.handlers import RotatingFileHandler
from typing import Optional, Dict, Any

from flask import Flask, redirect, render_template, request
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from authlib.integrations.flask_client import OAuth
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from werkzeug.middleware.proxy_fix import ProxyFix

db = SQLAlchemy()
migrate = Migrate()
oauth = OAuth()
limiter = Limiter(key_func=get_remote_address, default_limits=["200 per day", "50 per hour"])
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
        "FORCE_HTTPS": os.getenv("FORCE_HTTPS", "true").lower() == "true",
        "RATELIMIT_STORAGE_URI": os.getenv("RATELIMIT_STORAGE_URI", "memory://"),
        "LOG_LEVEL": os.getenv("LOG_LEVEL", "INFO"),
    }
    app.config.update(default_config)
    if config:
        app.config.update(config)

    app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

    # init extensions
    db.init_app(app)
    migrate.init_app(app, db)
    oauth.init_app(app)
    limiter.init_app(app)
    oauth.register(
        name="google",
        client_id=app.config.get("GOOGLE_CLIENT_ID"),
        client_secret=app.config.get("GOOGLE_CLIENT_SECRET"),
        server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
        client_kwargs={"scope": "openid email profile"},
    )

    from app.routes import register_blueprints
    register_blueprints(app)
    _configure_logging(app)
    _register_security_handlers(app)

    return app


def _configure_logging(app: Flask) -> None:
    logs_dir = os.path.join(os.path.dirname(BASE_DIR), "logs")
    os.makedirs(logs_dir, exist_ok=True)

    log_level_name = str(app.config.get("LOG_LEVEL", "INFO")).upper()
    log_level = getattr(logging, log_level_name, logging.INFO)
    formatter = logging.Formatter(
        "%(asctime)s %(levelname)s [%(name)s] %(message)s"
    )

    if not any(isinstance(handler, RotatingFileHandler) for handler in app.logger.handlers):
        file_handler = RotatingFileHandler(
            os.path.join(logs_dir, "app.log"),
            maxBytes=1_000_000,
            backupCount=5,
            encoding="utf-8",
        )
        file_handler.setLevel(log_level)
        file_handler.setFormatter(formatter)
        app.logger.addHandler(file_handler)

    app.logger.setLevel(log_level)


def _register_security_handlers(app: Flask) -> None:
    @app.before_request
    def enforce_https():
        if app.debug or app.testing or not app.config.get("FORCE_HTTPS", True):
            return None

        host = (request.host or "").split(":")[0].lower()
        if host in {"127.0.0.1", "localhost"}:
            return None

        forwarded_proto = request.headers.get("X-Forwarded-Proto", "")
        is_secure_request = request.is_secure or forwarded_proto == "https"
        if is_secure_request:
            return None

        secure_url = request.url.replace("http://", "https://", 1)
        return redirect(secure_url, code=301)

    @app.after_request
    def log_request(response):
        app.logger.info(
            "%s %s -> %s",
            request.method,
            request.path,
            response.status_code,
        )
        return response

    @app.errorhandler(404)
    def handle_404(_error):
        app.logger.warning("404 Not Found: %s", request.path)
        return render_template("404.html"), 404

    @app.errorhandler(429)
    def handle_429(_error):
        app.logger.warning("429 Rate Limit: %s", request.path)
        return render_template("429.html"), 429
