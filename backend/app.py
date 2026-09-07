"""
FIXCONNECT - Flask Application Factory & Server
Initializes configurations, database, extensions, route blueprints,
and static frontend file serving.
ZERO external API dependencies.
"""

import os
from flask import Flask, send_from_directory, jsonify
from backend.config import config_by_name, Config
from backend.extensions import db, cors
from backend.routes import register_routes
from backend.utils.response import api_error

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
FRONTEND_DIR = os.path.join(PROJECT_ROOT, 'frontend')


def create_app(config_name=None):
    """Application factory for FixConnect."""
    if config_name is None:
        config_name = os.getenv('FLASK_ENV', 'development')

    app = Flask(
        __name__,
        static_folder=FRONTEND_DIR,
        static_url_path='/frontend'
    )

    # Load configuration
    app_config = config_by_name.get(config_name, Config)
    app.config.from_object(app_config)

    # Initialize extensions
    db.init_app(app)
    cors.init_app(app, resources={r"/api/*": {"origins": "*"}}, supports_credentials=True)

    # Register all modular REST blueprints
    register_routes(app)

    # ------------------------------------------------------------------------
    # Static & Frontend Serving (Serves Phase 1 UI seamlessly)
    # ------------------------------------------------------------------------
    @app.route('/')
    def serve_index():
        return send_from_directory(PROJECT_ROOT, 'index.html')

    @app.route('/<path:subpath>')
    def serve_frontend_pages(subpath):
        # 1. Check if file exists in frontend/
        frontend_file = os.path.join(FRONTEND_DIR, subpath)
        if os.path.exists(frontend_file) and os.path.isfile(frontend_file):
            return send_from_directory(FRONTEND_DIR, subpath)

        # 2. Check if file exists in root (e.g. README.md, index.html)
        root_file = os.path.join(PROJECT_ROOT, subpath)
        if os.path.exists(root_file) and os.path.isfile(root_file):
            return send_from_directory(PROJECT_ROOT, subpath)

        return api_error(f"Resource '{subpath}' not found", status_code=404)

    # ------------------------------------------------------------------------
    # Global Error Handlers
    # ------------------------------------------------------------------------
    @app.errorhandler(400)
    def bad_request_error(e):
        return api_error("Bad Request: Invalid data provided", status_code=400)

    @app.errorhandler(404)
    def not_found_error(e):
        return api_error("Resource not found", status_code=404)

    @app.errorhandler(405)
    def method_not_allowed_error(e):
        return api_error("HTTP method not allowed for this endpoint", status_code=405)

    @app.errorhandler(500)
    def internal_server_error(e):
        return api_error("Internal server error. Please try again later.", status_code=500)

    # ------------------------------------------------------------------------
    # Auto-initialize DB tables on startup if empty
    # ------------------------------------------------------------------------
    with app.app_context():
        try:
            db.create_all()
            from backend.models import User
            if not User.query.first():
                from database.init_db import seed_via_models
                print("Database tables empty. Seeding initial development data...")
                seed_via_models(app)
        except Exception as exc:
            print(f"Database startup notice: {exc}")

    return app


if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    app = create_app()
    print(f"============================================================")
    print(f" FIXCONNECT PLATFORM BACKEND (PHASE 2)")
    print(f" URL: http://localhost:{port}")
    print(f" Database: {app.config['SQLALCHEMY_DATABASE_URI']}")
    print(f" External APIs: STRICTLY ZERO (No Google Maps / OpenAI / Payments)")
    print(f"============================================================")
    app.run(host='0.0.0.0', port=port, debug=True)
