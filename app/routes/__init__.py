from flask import Flask

from .site_routes import main_bp

__all__ = ["register_blueprints", "main_bp"]


def register_blueprints(app: Flask) -> None:
    """Attach all application blueprints."""
    app.register_blueprint(main_bp)
