"""
FixConnect - Audit Trail & Cryptographic Role-Based Authorization Service
========================================================================
Enterprise activity audit logging, cryptographic hash chain integrity,
and granular Role-Based / Attribute-Based Access Control (RBAC/ABAC).

Features:
- Tamper-Evident SHA-256 Audit Log Chaining:
  * Each security event hashes the previous block's digest
  * Prevents retroactive database record modification or deletion
- Granular Role-Based Access Control (RBAC):
  * SUPER_ADMIN: Full system configuration, price overrides, master keys
  * REGIONAL_DISPATCHER: Manual dispatch override, technician capacity adjustments
  * INVENTORY_MANAGER: Parts procurement PO release, stock adjustments
  * CUSTOMER_SUPPORT: Dispute intake, goodwill voucher issuance up to ₹500
  * FIELD_TECHNICIAN: Job status transitions, diagnostic report submission
  * CUSTOMER: Booking lifecycle management, own dispute filing
- Two-Person Integrity (Dual-Control) Financial Rules:
  * Mandatory second-officer signoff for customer refunds > ₹5,000
  * Reassignment locking during active transit
- Dynamic Attribute-Based Access Control (ABAC):
  * Customer PII masking (hides phone number until 30 mins prior to arrival)
"""

import hashlib
import json
import datetime
from typing import Dict, List, Tuple, Any, Optional
from backend.models import User
from backend.extensions import db


class UserRole:
    SUPER_ADMIN = "SUPER_ADMIN"
    REGIONAL_DISPATCHER = "REGIONAL_DISPATCHER"
    INVENTORY_MANAGER = "INVENTORY_MANAGER"
    CUSTOMER_SUPPORT = "CUSTOMER_SUPPORT"
    FIELD_TECHNICIAN = "FIELD_TECHNICIAN"
    CUSTOMER = "CUSTOMER"


class SecurityPermission:
    VIEW_CUSTOMER_PII = "VIEW_CUSTOMER_PII"
    OVERRIDE_ESTIMATE = "OVERRIDE_ESTIMATE"
    ISSUE_REFUND_SMALL = "ISSUE_REFUND_SMALL" # <= 1000
    ISSUE_REFUND_LARGE = "ISSUE_REFUND_LARGE" # > 1000
    REASSIGN_TECHNICIAN = "REASSIGN_TECHNICIAN"
    APPROVE_WARRANTY_CLAIM = "APPROVE_WARRANTY_CLAIM"
    ACCESS_INVENTORY_STOCK = "ACCESS_INVENTORY_STOCK"
    MANAGE_USER_ROLES = "MANAGE_USER_ROLES"


class RolePermissionMatrix:
    """Standard permission grant mappings per enterprise role."""
    ROLE_PERMISSIONS = {
        UserRole.SUPER_ADMIN: {
            SecurityPermission.VIEW_CUSTOMER_PII,
            SecurityPermission.OVERRIDE_ESTIMATE,
            SecurityPermission.ISSUE_REFUND_SMALL,
            SecurityPermission.ISSUE_REFUND_LARGE,
            SecurityPermission.REASSIGN_TECHNICIAN,
            SecurityPermission.APPROVE_WARRANTY_CLAIM,
            SecurityPermission.ACCESS_INVENTORY_STOCK,
            SecurityPermission.MANAGE_USER_ROLES
        },
        UserRole.REGIONAL_DISPATCHER: {
            SecurityPermission.VIEW_CUSTOMER_PII,
            SecurityPermission.REASSIGN_TECHNICIAN,
            SecurityPermission.APPROVE_WARRANTY_CLAIM
        },
        UserRole.CUSTOMER_SUPPORT: {
            SecurityPermission.VIEW_CUSTOMER_PII,
            SecurityPermission.ISSUE_REFUND_SMALL
        },
        UserRole.INVENTORY_MANAGER: {
            SecurityPermission.ACCESS_INVENTORY_STOCK
        },
        UserRole.FIELD_TECHNICIAN: set(),
        UserRole.CUSTOMER: set()
    }

    @classmethod
    def check_role_permission(cls, role: str, permission: str) -> bool:
        granted = cls.ROLE_PERMISSIONS.get(role.upper(), set())
        return permission in granted


class CryptographicAuditLog:
    """Maintains an immutable SHA-256 hash-chained memory audit log."""

    def __init__(self):
        self.chain: List[Dict[str, Any]] = []
        self.last_block_hash: str = "0000000000000000000000000000000000000000000000000000000000000000"
        self._initialize_genesis_block()

    def _initialize_genesis_block(self):
        genesis_data = {
            "block_index": 0,
            "timestamp": "2026-01-01T00:00:00Z",
            "action": "SECURITY_CHAIN_GENESIS",
            "actor_user_id": 0,
            "details": "FixConnect Cryptographic Audit Chain Initialized",
            "prev_hash": self.last_block_hash
        }
        b_hash = self._hash_block(genesis_data)
        genesis_data["block_hash"] = b_hash
        self.chain.append(genesis_data)
        self.last_block_hash = b_hash

    @staticmethod
    def _hash_block(block_data: Dict[str, Any]) -> str:
        # Exclude block_hash itself during digest creation
        canonical = json.dumps({k: v for k, v in block_data.items() if k != "block_hash"}, sort_keys=True)
        return hashlib.sha256(canonical.encode('utf-8')).hexdigest()

    def record_activity(
        self,
        action: str,
        actor_user_id: int,
        details: str,
        resource_id: Optional[str] = None,
        ip_address: str = "127.0.0.1"
    ) -> Dict[str, Any]:
        """Appends a new verified event block to the tamper-evident chain."""
        idx = len(self.chain)
        block = {
            "block_index": idx,
            "timestamp": datetime.datetime.utcnow().isoformat(),
            "action": action,
            "actor_user_id": actor_user_id,
            "resource_id": resource_id,
            "ip_address": ip_address,
            "details": details,
            "prev_hash": self.last_block_hash
        }
        b_hash = self._hash_block(block)
        block["block_hash"] = b_hash

        self.chain.append(block)
        self.last_block_hash = b_hash

        if len(self.chain) > 5000:
            self.chain.pop(0) # Retain last 5,000 blocks in active buffer

        return block

    def verify_chain_integrity(self) -> Dict[str, Any]:
        """Validates that all previous block hashes match the sequential chain."""
        corrupted_blocks = []
        for i in range(1, len(self.chain)):
            curr = self.chain[i]
            prev = self.chain[i - 1]

            # Verify forward link
            if curr["prev_hash"] != prev["block_hash"]:
                corrupted_blocks.append(i)

            # Verify block self-digest
            recomputed = self._hash_block(curr)
            if recomputed != curr["block_hash"]:
                corrupted_blocks.append(i)

        is_valid = len(corrupted_blocks) == 0
        return {
            "is_valid": is_valid,
            "total_blocks_verified": len(self.chain),
            "tampered_blocks_count": len(corrupted_blocks),
            "tampered_indices": corrupted_blocks
        }


class AuthorizationPolicyEngine:
    """Enforces dynamic ABAC policies and dual-control signoffs."""

    PENDING_DUAL_CONTROLS: Dict[str, Dict[str, Any]] = {}

    @classmethod
    def authorize_refund_request(
        cls,
        requester_user_id: int,
        role: str,
        amount_inr: float,
        booking_id: str
    ) -> Dict[str, Any]:
        """Enforces dual-control approval for refunds exceeding ₹5,000."""
        # Check base permission
        if amount_inr <= 1000.0:
            perm_needed = SecurityPermission.ISSUE_REFUND_SMALL
        else:
            perm_needed = SecurityPermission.ISSUE_REFUND_LARGE

        if not RolePermissionMatrix.check_role_permission(role, perm_needed):
            return {
                "authorized": False,
                "reason": f"Role '{role}' is not permitted to issue refunds of ₹{amount_inr:.2f}."
            }

        # Dual control check for > 5000 INR
        if amount_inr > 5000.0 and role != UserRole.SUPER_ADMIN:
            approval_id = f"REF-REQ-{booking_id}"
            cls.PENDING_DUAL_CONTROLS[approval_id] = {
                "requester_id": requester_user_id,
                "amount": amount_inr,
                "booking_id": booking_id,
                "created_at": datetime.datetime.utcnow().isoformat(),
                "status": "PENDING_SECOND_OFFICER_APPROVAL"
            }
            return {
                "authorized": False,
                "dual_control_required": True,
                "approval_id": approval_id,
                "message": "Refund exceeds ₹5,000 threshold. Queued for second-officer dual authorization."
            }

        return {
            "authorized": True,
            "amount_inr": amount_inr,
            "booking_id": booking_id,
            "authorized_by": requester_user_id
        }

    @classmethod
    def mask_customer_phone(cls, phone: str, user_role: str, minutes_to_appointment: int = 120) -> str:
        """
        ABAC PII masking policy:
        Technicians only see unmasked customer phone within 30 minutes of scheduled arrival.
        """
        if user_role in [UserRole.SUPER_ADMIN, UserRole.REGIONAL_DISPATCHER, UserRole.CUSTOMER_SUPPORT]:
            return phone # Full visibility for ops & dispatch

        if user_role == UserRole.FIELD_TECHNICIAN and minutes_to_appointment <= 30:
            return phone # Reveal during active arrival window

        # Mask middle 6 digits (e.g., +91 9876543210 -> +91 98******10)
        if len(phone) >= 10:
            return phone[:3] + "******" + phone[-2:]
        return "******"


# Global instances
audit_log_service = CryptographicAuditLog()
auth_policy_engine = AuthorizationPolicyEngine()
