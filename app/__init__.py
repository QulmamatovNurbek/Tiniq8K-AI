import os
from flask import Flask
from app.config import config_by_name


def create_app(config_name: str = "default") -> Flask:
    """Application factory — creates and configures the Flask app."""
    app = Flask(
        __name__,
        template_folder=os.path.join(os.path.dirname(__file__), "..", "templates"),
        static_folder=os.path.join(os.path.dirname(__file__), "..", "static"),
    )

    # Load config
    app.config.from_object(config_by_name[config_name])

    # Ensure required directories exist
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    os.makedirs(app.config["OUTPUT_FOLDER"], exist_ok=True)

    # Register blueprints
    from app.routes import main_bp
    app.register_blueprint(main_bp)

    # Register error handlers
    from app.errors import register_error_handlers
    register_error_handlers(app)

    return app
