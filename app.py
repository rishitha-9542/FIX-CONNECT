"""
FIXCONNECT - Primary Application Server Entry Point
Runs the Flask application with full REST API blueprints,
static frontend serving, and database initialization.
ZERO external API dependencies.
"""

import os
import sys

# Ensure project root is in Python path
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from backend.app import create_app
from backend.database import db_health_check

app = create_app()

if __name__ == '__main__':
    host = os.getenv('HOST', '0.0.0.0')
    port = int(os.getenv('PORT', 5000))
    debug = os.getenv('FLASK_DEBUG', 'False').lower() in ('true', '1', 't')

    with app.app_context():
        status, msg = db_health_check()
        print(f"FixConnect Core Engine Initialized: {msg}")

    print(f"Starting FixConnect Platform Server on http://{host}:{port}")
    app.run(host=host, port=port, debug=debug)
