"""
FIXCONNECT - Multi-Branch & Franchise Service Hub Management Domain (`branch_ops`)
Exports ORM models cleanly without eagerly importing routes to prevent circular imports.
"""

from backend.domains.branch_ops.models import (
    BranchCapacityWindow,
    BranchEscalationTransfer,
    BranchRoyaltySettlement,
    BranchStaffAssignment,
    ServiceBranch,
)

__all__ = [
    'ServiceBranch',
    'BranchStaffAssignment',
    'BranchCapacityWindow',
    'BranchRoyaltySettlement',
    'BranchEscalationTransfer',
]
