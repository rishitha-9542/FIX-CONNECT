"""
FIXCONNECT - Production Application Entry Point & CLI
Provides platform bootstrap, database migrations/seeding, and server execution.
"""

import os
import sys
import argparse

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from backend.app import create_app
from database.init_db import init_database
from backend.extensions import db


def db_health_check():
    try:
        db.session.execute(db.text("SELECT 1"))
        return True, "Database connection operational"
    except Exception as e:
        return False, str(e)


def parse_args():
    parser = argparse.ArgumentParser(description="FixConnect Production Platform Engine")
    parser.add_argument('--init-db', action='store_true', help="Initialize and seed database schema")
    parser.add_argument('--health-check', action='store_true', help="Run database connectivity check")
    parser.add_argument('--host', default='127.0.0.1', help="Bind host address (default: 127.0.0.1)")
    parser.add_argument('--port', type=int, default=5000, help="Bind port number (default: 5000)")
    parser.add_argument('--debug', action='store_true', help="Enable debug mode")
    return parser.parse_args()


def main():
    args = parse_args()
    app = create_app()

    if args.init_db:
        print("Initializing FixConnect database schema and seed records...")
        init_database(app)
        print("Database initialization complete.")
        return 0

    if args.health_check:
        with app.app_context():
            ok, msg = db_health_check()
            print(f"Health Check: {'HEALTHY' if ok else 'UNHEALTHY'} - {msg}")
            return 0 if ok else 1

    print(f"Starting FixConnect Server on {args.host}:{args.port} (Debug: {args.debug})")
    app.run(host=args.host, port=args.port, debug=args.debug)
    return 0


if __name__ == '__main__':
    sys.exit(main())
