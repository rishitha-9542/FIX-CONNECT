"""
FIXCONNECT - Fine-Grained RBAC Matrix & Maker-Checker Governance Package
Exports ORM models at package level.
"""

from backend.domains.rbac_governance.models import (
    RolePermissionMatrix,
    UserScopedGrant,
    MakerCheckerRequest,
    SensitiveAccessAudit,
)

__all__ = [
    'RolePermissionMatrix',
    'UserScopedGrant',
    'MakerCheckerRequest',
    'SensitiveAccessAudit',
]
