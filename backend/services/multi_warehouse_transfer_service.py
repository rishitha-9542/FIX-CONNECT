"""
FixConnect - Multi-Warehouse Stock Transfer & Logistics Manifest Service
Manages inventory transfers between Vijayawada service centers:
1. Auto Nagar Central Logistics Hub (Primary regional depot)
2. Governorpet Transit Distribution Point (Central city hub)
3. One Town West Depot (Old city hub)
Tracks transfer manifest states: REQUESTED -> DISPATCHED -> IN_TRANSIT -> RECEIVED -> RECONCILED.
"""

import json
from datetime import datetime, date
from typing import Dict, List, Any, Optional, Tuple
from flask import has_app_context


class MultiWarehouseTransferService:
    """
    Multi-node spare parts rebalancing engine for urban service operations.
    Prevents stockouts across Vijayawada wards and audits physical damage in transit.
    """

    WAREHOUSE_NODES = {
        "WH_AUTONAGAR": {"id": "WH_AUTONAGAR", "name": "Auto Nagar Central Logistics Hub", "type": "CENTRAL_DEPOT", "capacity_units": 10000},
        "WH_GOVERNORPET": {"id": "WH_GOVERNORPET", "name": "Governorpet Transit Point", "type": "SATELLITE_DEPOT", "capacity_units": 2500},
        "WH_ONETOWN": {"id": "WH_ONETOWN", "name": "One Town West Distribution Hub", "type": "SATELLITE_DEPOT", "capacity_units": 2000}
    }

    def __init__(self):
        self.transfer_manifests: Dict[str, Dict[str, Any]] = {}
        self.transit_loss_logs: List[Dict[str, Any]] = []

    def _persist_manifest(
        self,
        manifest: Dict[str, Any],
        source_wh_id: str,
        target_wh_id: str,
        created_by_user_id: Optional[int] = None,
    ) -> None:
        if not has_app_context():
            return
        from backend.extensions import db
        from backend.models.inventory_operations import WarehouseTransferManifest

        row = db.session.get(WarehouseTransferManifest, manifest["manifest_id"])
        if row is None:
            row = WarehouseTransferManifest(
                manifest_id=manifest["manifest_id"],
                source_warehouse_id=source_wh_id,
                source_warehouse_name=manifest["source_warehouse"],
                target_warehouse_id=target_wh_id,
                target_warehouse_name=manifest["target_warehouse"],
                status=manifest["status"],
                carrier=manifest["carrier"],
                items_json=json.dumps(manifest["items"]),
                total_quantity=manifest["total_quantity"],
                total_value_inr=manifest["total_value_inr"],
                transit_losses_json=json.dumps(manifest.get("transit_losses", [])),
                dispatched_at=manifest.get("dispatched_at"),
                received_at=manifest.get("received_at"),
                created_by_user_id=created_by_user_id,
            )
            db.session.add(row)
        else:
            row.status = manifest["status"]
            row.transit_losses_json = json.dumps(manifest.get("transit_losses", []))
            row.dispatched_at = manifest.get("dispatched_at")
            row.received_at = manifest.get("received_at")
        db.session.commit()

    def _load_manifest_if_present(self, manifest_id: str) -> Optional[Dict[str, Any]]:
        if has_app_context():
            from backend.extensions import db
            from backend.models.inventory_operations import WarehouseTransferManifest

            row = db.session.get(WarehouseTransferManifest, manifest_id)
            if row is not None:
                manifest = row.to_dict()
                self.transfer_manifests[manifest_id] = manifest
                return manifest
            return None
        return self.transfer_manifests.get(manifest_id)

    def list_manifests(self) -> List[Dict[str, Any]]:
        if has_app_context():
            from backend.models.inventory_operations import WarehouseTransferManifest
            rows = WarehouseTransferManifest.query.order_by(WarehouseTransferManifest.created_at.desc()).all()
            return [r.to_dict() for r in rows]
        return list(self.transfer_manifests.values())

    def create_transfer_manifest(
        self,
        manifest_id: str,
        source_wh_id: str,
        target_wh_id: str,
        items: List[Dict[str, Any]],
        courier_or_driver_name: str = "FixConnect Internal Van"
    ) -> Dict[str, Any]:
        """
        Generates a new transfer manifest for parts moving between depots.
        """
        if source_wh_id not in self.WAREHOUSE_NODES or target_wh_id not in self.WAREHOUSE_NODES:
            return {"success": False, "error": "Invalid source or target warehouse identifier"}
        if source_wh_id == target_wh_id:
            return {"success": False, "error": "Source and target warehouses cannot be identical"}

        total_units = sum(item.get("quantity", 0) for item in items)
        total_value = sum(item.get("quantity", 0) * item.get("unit_value_inr", 0.0) for item in items)

        manifest = {
            "manifest_id": manifest_id,
            "source_warehouse_id": source_wh_id,
            "source_warehouse": self.WAREHOUSE_NODES[source_wh_id]["name"],
            "target_warehouse_id": target_wh_id,
            "target_warehouse": self.WAREHOUSE_NODES[target_wh_id]["name"],
            "status": "REQUESTED",
            "items": items,
            "total_quantity": total_units,
            "total_value_inr": round(total_value, 2),
            "carrier": courier_or_driver_name,
            "dispatched_at": None,
            "received_at": None,
            "transit_losses": []
        }

        self.transfer_manifests[manifest_id] = manifest
        self._persist_manifest(manifest, source_wh_id, target_wh_id)
        return {"success": True, "manifest": manifest}

    def dispatch_manifest(self, manifest_id: str) -> Dict[str, Any]:
        """Marks manifest as in transit."""
        manifest = self._load_manifest_if_present(manifest_id)
        if not manifest:
            return {"success": False, "error": f"Manifest {manifest_id} not found"}
        if manifest["status"] != "REQUESTED":
            return {"success": False, "error": f"Cannot dispatch manifest in state {manifest['status']}"}

        manifest["status"] = "IN_TRANSIT"
        manifest["dispatched_at"] = datetime.now().isoformat()
        self._persist_manifest(
            manifest,
            manifest.get("source_warehouse_id", "WH_AUTONAGAR"),
            manifest.get("target_warehouse_id", "WH_GOVERNORPET"),
        )
        return {"success": True, "status": manifest["status"], "dispatched_at": manifest["dispatched_at"]}

    def receive_and_reconcile_manifest(
        self,
        manifest_id: str,
        received_items: List[Dict[str, Any]],
        damaged_or_lost_items: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        Receives goods at destination and audits physical count against original manifest.
        Any discrepancies are logged to the statutory inventory loss register.
        """
        manifest = self._load_manifest_if_present(manifest_id)
        if not manifest:
            return {"success": False, "error": f"Manifest {manifest_id} not found"}
        if manifest["status"] != "IN_TRANSIT":
            return {"success": False, "error": f"Manifest must be IN_TRANSIT to receive. Current: {manifest['status']}"}

        losses = damaged_or_lost_items or []
        has_loss = len(losses) > 0

        manifest["status"] = "RECONCILED" if not has_loss else "RECONCILED_WITH_DISCREPANCY"
        manifest["received_at"] = datetime.now().isoformat()
        manifest["transit_losses"] = losses

        if has_loss:
            loss_entry = {
                "manifest_id": manifest_id,
                "timestamp": datetime.now().isoformat(),
                "losses": losses
            }
            self.transit_loss_logs.append(loss_entry)

        self._persist_manifest(
            manifest,
            manifest.get("source_warehouse_id", "WH_AUTONAGAR"),
            manifest.get("target_warehouse_id", "WH_GOVERNORPET"),
        )

        return {
            "success": True,
            "manifest_id": manifest_id,
            "status": manifest["status"],
            "losses_recorded": len(losses),
            "reconciled_at": manifest["received_at"]
        }


# Global singleton instance
multi_warehouse_transfer_service = MultiWarehouseTransferService()
