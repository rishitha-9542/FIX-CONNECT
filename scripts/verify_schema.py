"""
FIXCONNECT - Standalone Database Schema Parity & Migration Verification Script
Exits non-zero if ORM metadata tables or required columns are missing from target DB.
"""

import json
import os
import sys

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from backend.app import create_app
from backend.extensions import db
from backend.utils.schema_audit import audit_metadata_parity


def main() -> int:
    app = create_app()
    with app.app_context():
        report = audit_metadata_parity(db)
        print(json.dumps(report, indent=2))
        return 0 if report["is_consistent"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
