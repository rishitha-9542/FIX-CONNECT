"""
FIXCONNECT - Flask Application Factory & Server
Initializes configurations, database, extensions, route blueprints,
and static frontend file serving.
ZERO external API dependencies.
"""

import os
import time
from flask import Flask, send_from_directory, jsonify
from backend.config import config_by_name, Config
from backend.extensions import db, cors
from backend.routes import register_routes
from backend.middleware.request_guard import register_request_guard
from backend.utils.db_indexes import ensure_performance_indexes
from backend.utils.response import api_error

APP_STARTED_AT = time.monotonic()

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
FRONTEND_DIR = os.path.abspath(os.path.join(PROJECT_ROOT, 'frontend'))

ALLOWED_FRONTEND_EXTENSIONS = {
    '.html', '.css', '.js', '.json', '.svg',
    '.png', '.jpg', '.jpeg', '.webp', '.ico',
    '.woff', '.woff2', '.ttf'
}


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
    if config_name == 'production' and hasattr(app_config, 'validate_production_settings'):
        app_config.validate_production_settings()
    app.config.from_object(app_config)

    # Initialize extensions with explicit allowlisted origins (no wildcard with credentials)
    db.init_app(app)
    cors.init_app(
        app,
        resources={r"/api/*": {"origins": app.config.get('CORS_ORIGINS', ['http://localhost:5000'])}},
        supports_credentials=True
    )

    # Register request correlation, latency, CSP/cache headers, and rate limits
    register_request_guard(app)

    # Register all modular REST blueprints
    register_routes(app)

    @app.route('/api/health', methods=['GET'])
    def health_check():
        return jsonify({'success': True, 'data': {'status': 'ok'}}), 200

    @app.route('/api/health/live', methods=['GET'])
    def health_liveness():
        uptime_seconds = round(time.monotonic() - APP_STARTED_AT, 2)
        return jsonify({'success': True, 'data': {'status': 'alive', 'uptime_seconds': uptime_seconds}}), 200

    @app.route('/api/health/ready', methods=['GET'])
    def health_readiness():
        try:
            db.session.execute(db.text('SELECT 1'))
            return jsonify({'success': True, 'data': {'status': 'ready', 'database': 'connected'}}), 200
        except Exception:
            return jsonify({'success': False, 'data': {'status': 'not_ready', 'database': 'unreachable'}}), 503

    # ------------------------------------------------------------------------
    # Static & Frontend Serving (Strictly confined to index.html and frontend/)
    # ------------------------------------------------------------------------
    @app.route('/')
    def serve_index():
        return send_from_directory(PROJECT_ROOT, 'index.html')

    @app.route('/index.html')
    def serve_index_explicit():
        return send_from_directory(PROJECT_ROOT, 'index.html')

    @app.route('/<path:subpath>')
    def serve_frontend_pages(subpath):
        # Reject dotfiles, traversal attempts, and non-asset extensions
        normalized_parts = subpath.replace('\\', '/').split('/')
        if any(not part or part in {'.', '..'} or part.startswith('.') for part in normalized_parts):
            return api_error("Resource not found", status_code=404)

        _, ext = os.path.splitext(subpath)
        if ext.lower() not in ALLOWED_FRONTEND_EXTENSIONS:
            return api_error("Resource not found", status_code=404)

        frontend_real = os.path.realpath(FRONTEND_DIR)
        candidate_real = os.path.realpath(os.path.join(FRONTEND_DIR, subpath))
        if not candidate_real.startswith(frontend_real + os.sep):
            return api_error("Resource not found", status_code=404)

        if os.path.isfile(candidate_real):
            return send_from_directory(FRONTEND_DIR, subpath)

        return api_error(f"Resource '{subpath}' not found", status_code=404)

    @app.after_request
    def apply_security_headers(response):
        response.headers.setdefault('X-Content-Type-Options', 'nosniff')
        response.headers.setdefault('X-Frame-Options', 'DENY')
        response.headers.setdefault('Referrer-Policy', 'strict-origin-when-cross-origin')
        response.headers.setdefault('Permissions-Policy', 'geolocation=(self)')
        return response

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

    @app.errorhandler(429)
    def too_many_requests_error(e):
        return api_error("Too many requests. Please try again later.", status_code=429)

    @app.errorhandler(500)
    def internal_server_error(e):
        return api_error("Internal server error. Please try again later.", status_code=500)

    # ------------------------------------------------------------------------
    # Auto-initialize DB tables on startup if empty (never auto-seed in production)
    # ------------------------------------------------------------------------
    with app.app_context():
        try:
            db.create_all()
            ensure_performance_indexes(db.session)
            from backend.models import User
            if config_name != 'production' and not User.query.first():
                from database.init_db import seed_via_models
                print("Database tables empty. Seeding initial development data...")
                seed_via_models(app)
        except Exception as exc:
            print(f"Database startup notice: {exc}")

    return app


if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    host = os.getenv('HOST', '127.0.0.1')
    debug_mode = os.getenv('FLASK_DEBUG', '0') == '1'
    app = create_app()
    print(f"============================================================")
    print(f" FIXCONNECT PLATFORM BACKEND (PHASE 2)")
    print(f" URL: http://{host}:{port}")
    print(f" Database: {app.config['SQLALCHEMY_DATABASE_URI']}")
    print(f" External APIs: STRICTLY ZERO (No Google Maps / OpenAI / Payments)")
    print(f"============================================================")
    app.run(host=host, port=port, debug=debug_mode)
