"""
FixConnect - Inventory Procurement & Supply Chain Optimization Service
Implements Economic Order Quantity (EOQ), Reorder Point (ROP) with safety stock,
multi-vendor procurement quotation comparison across Andhra Pradesh distributors,
and formal purchase order (PO) lifecycle state machine.
"""

import json
import math
from datetime import datetime, date, timedelta
from typing import Dict, List, Any, Optional, Tuple
from flask import has_app_context


class InventoryProcurementService:
    """
    Enterprise spare parts procurement optimization service.
    Balances holding costs against stockout risks for Vijayawada service centers.
    """

    # Approved Andhra Pradesh regional distributors
    APPROVED_DISTRIBUTORS = [
        {
            "id": "DIST_VJA_01",
            "name": "Auto Nagar Spares & Electricals Co.",
            "hub": "Auto Nagar Industrial Estate, Vijayawada",
            "lead_time_days": 1,
            "rating": 4.8,
            "payment_terms": "NET_30"
        },
        {
            "id": "DIST_VJA_02",
            "name": "MG Road HVAC Distributors Ltd.",
            "hub": "Governorpet, Vijayawada",
            "lead_time_days": 1,
            "rating": 4.9,
            "payment_terms": "NET_15"
        },
        {
            "id": "DIST_GNT_01",
            "name": "Amaravati Electronic Spares Hub",
            "hub": "Guntur Main Road",
            "lead_time_days": 2,
            "rating": 4.6,
            "payment_terms": "NET_45"
        }
    ]

    def __init__(self):
        self.purchase_orders: Dict[str, Dict[str, Any]] = {}
        self.stock_alerts: List[Dict[str, Any]] = []

    def _distributor_name(self, distributor_id: str) -> str:
        dist = next((d for d in self.APPROVED_DISTRIBUTORS if d["id"] == distributor_id), None)
        return dist["name"] if dist else distributor_id

    def _persist_po(self, po_record: Dict[str, Any], created_by_user_id: Optional[int] = None) -> None:
        if not has_app_context():
            return
        from backend.extensions import db
        from backend.models.inventory_operations import PurchaseOrder

        row = db.session.get(PurchaseOrder, po_record["po_number"])
        if row is None:
            row = PurchaseOrder(
                po_number=po_record["po_number"],
                distributor_id=po_record["distributor_id"],
                distributor_name=po_record.get("distributor_name") or self._distributor_name(po_record["distributor_id"]),
                destination_hub=po_record["destination_hub"],
                status=po_record["status"],
                items_json=json.dumps(po_record["items"]),
                subtotal=po_record["subtotal"],
                gst_amount=po_record["gst_amount"],
                grand_total=po_record["grand_total"],
                audit_trail_json=json.dumps(po_record["audit_trail"]),
                created_by_user_id=created_by_user_id,
            )
            db.session.add(row)
        else:
            row.status = po_record["status"]
            row.items_json = json.dumps(po_record["items"])
            row.subtotal = po_record["subtotal"]
            row.gst_amount = po_record["gst_amount"]
            row.grand_total = po_record["grand_total"]
            row.audit_trail_json = json.dumps(po_record["audit_trail"])
        db.session.commit()

    def _load_po_if_present(self, po_number: str) -> Optional[Dict[str, Any]]:
        if has_app_context():
            from backend.extensions import db
            from backend.models.inventory_operations import PurchaseOrder

            row = db.session.get(PurchaseOrder, po_number)
            if row is not None:
                record = row.to_dict()
                self.purchase_orders[po_number] = record
                return record
            return None
        return self.purchase_orders.get(po_number)

    def list_purchase_orders(self) -> List[Dict[str, Any]]:
        if has_app_context():
            from backend.models.inventory_operations import PurchaseOrder
            rows = PurchaseOrder.query.order_by(PurchaseOrder.created_at.desc()).all()
            return [r.to_dict() for r in rows]
        return list(self.purchase_orders.values())

    def get_procurement_summary(self) -> Dict[str, Any]:
        orders = self.list_purchase_orders()
        active_statuses = {"DRAFT", "ISSUED", "ACKNOWLEDGED", "IN_TRANSIT", "RECEIVED", "QC_PASSED"}
        active_orders = [o for o in orders if o.get("status") in active_statuses]
        committed_value = round(sum(float(o.get("grand_total", 0.0)) for o in active_orders), 2)
        avg_lead = round(
            sum(d["lead_time_days"] for d in self.APPROVED_DISTRIBUTORS) / len(self.APPROVED_DISTRIBUTORS),
            1,
        )
        return {
            "active_orders_count": len(active_orders),
            "total_orders_count": len(orders),
            "committed_value_inr": committed_value,
            "average_lead_time_days": avg_lead,
            "distributors": self.APPROVED_DISTRIBUTORS,
        }

    def calculate_economic_order_quantity(
        self,
        annual_demand_units: float,
        ordering_cost_per_po: float,
        annual_holding_cost_per_unit: float
    ) -> Dict[str, Any]:
        """
        Calculates Economic Order Quantity (EOQ) via classic Wilson-Harris formula:
        EOQ = sqrt( (2 * D * S) / H )
        where:
        D = Annual demand in units
        S = Fixed cost per purchase order
        H = Annual holding cost per unit
        """
        if annual_demand_units <= 0 or ordering_cost_per_po <= 0 or annual_holding_cost_per_unit <= 0:
            return {
                "eoq_units": 0,
                "annual_orders_count": 0,
                "total_annual_cost": 0.0,
                "error": "Input parameters must be positive numbers"
            }

        eoq = math.sqrt((2.0 * annual_demand_units * ordering_cost_per_po) / annual_holding_cost_per_unit)
        optimal_order_qty = max(1, int(round(eoq)))

        orders_per_year = round(annual_demand_units / optimal_order_qty, 1)
        annual_ordering_cost = (annual_demand_units / optimal_order_qty) * ordering_cost_per_po
        annual_holding_cost = (optimal_order_qty / 2.0) * annual_holding_cost_per_unit
        total_inventory_cost = round(annual_ordering_cost + annual_holding_cost, 2)

        return {
            "eoq_units": optimal_order_qty,
            "annual_demand": annual_demand_units,
            "orders_per_year": orders_per_year,
            "annual_ordering_cost": round(annual_ordering_cost, 2),
            "annual_holding_cost": round(annual_holding_cost, 2),
            "total_inventory_cost": total_inventory_cost
        }

    def calculate_reorder_point_with_safety_stock(
        self,
        daily_usage_units: float,
        lead_time_days: int,
        service_level_z_score: float = 1.65,  # 95% service level
        demand_std_dev: float = 2.0
    ) -> Dict[str, Any]:
        """
        Calculates Reorder Point (ROP):
        ROP = (Daily Demand * Lead Time) + Safety Stock
        Safety Stock = Z * sqrt(Lead Time) * std_dev
        """
        base_demand_lead_time = daily_usage_units * lead_time_days
        safety_stock = service_level_z_score * math.sqrt(lead_time_days) * demand_std_dev
        safety_stock_units = int(math.ceil(safety_stock))

        reorder_point = int(math.ceil(base_demand_lead_time + safety_stock_units))

        return {
            "daily_usage": daily_usage_units,
            "lead_time_days": lead_time_days,
            "lead_time_demand": round(base_demand_lead_time, 1),
            "safety_stock_units": safety_stock_units,
            "reorder_point_units": reorder_point
        }

    def evaluate_distributor_quotations(
        self,
        sku: str,
        required_quantity: int,
        vendor_quotes: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Ranks distributor bids based on unit price, delivery speed, and payment credit terms.
        """
        evaluated = []
        for quote in vendor_quotes:
            dist_id = quote.get("distributor_id")
            dist_info = next((d for d in self.APPROVED_DISTRIBUTORS if d["id"] == dist_id), None)

            unit_price = quote.get("unit_price_inr", 0.0)
            shipping_inr = quote.get("shipping_fee_inr", 0.0)
            promised_lead_days = quote.get("promised_lead_days", 1)

            total_materials = unit_price * required_quantity
            grand_total = total_materials + shipping_inr

            # Ranking metric: lower total price with delivery bonus
            score = (grand_total * 0.7) + (promised_lead_days * 150.0)

            evaluated.append({
                "distributor_id": dist_id,
                "distributor_name": dist_info["name"] if dist_info else quote.get("distributor_name"),
                "unit_price": unit_price,
                "quantity": required_quantity,
                "materials_total": round(total_materials, 2),
                "shipping_fee": shipping_inr,
                "grand_total": round(grand_total, 2),
                "lead_days": promised_lead_days,
                "evaluation_score": round(score, 1)
            })

        # Sort ascending by composite cost score
        evaluated.sort(key=lambda x: x["evaluation_score"])
        recommended = evaluated[0] if evaluated else None

        return {
            "sku": sku,
            "required_quantity": required_quantity,
            "quotes_evaluated_count": len(evaluated),
            "recommended_bid": recommended,
            "all_bids": evaluated
        }

    def create_purchase_order(
        self,
        po_number: str,
        distributor_id: str,
        line_items: List[Dict[str, Any]],
        destination_hub: str = "Vijayawada Central Logistics, Auto Nagar"
    ) -> Dict[str, Any]:
        """
        Creates a formal Purchase Order with state machine tracking:
        DRAFT -> ISSUED -> ACKNOWLEDGED -> IN_TRANSIT -> RECEIVED -> QC_PASSED
        """
        subtotal = 0.0
        processed_items = []

        for item in line_items:
            qty = item.get("quantity", 1)
            rate = item.get("unit_rate", 0.0)
            line_cost = qty * rate
            subtotal += line_cost
            processed_items.append({
                "sku": item.get("sku"),
                "description": item.get("description"),
                "quantity": qty,
                "unit_rate": rate,
                "line_total": round(line_cost, 2)
            })

        # 18% GST for spare parts
        gst_18 = round(subtotal * 0.18, 2)
        grand_total = round(subtotal + gst_18, 2)

        po_record = {
            "po_number": po_number,
            "distributor_id": distributor_id,
            "distributor_name": self._distributor_name(distributor_id),
            "created_at": datetime.now().isoformat(),
            "status": "ISSUED",
            "destination_hub": destination_hub,
            "items": processed_items,
            "subtotal": round(subtotal, 2),
            "gst_amount": gst_18,
            "grand_total": grand_total,
            "audit_trail": [
                {"timestamp": datetime.now().isoformat(), "action": "PO_CREATED_AND_ISSUED", "actor": "Automated Procurement Engine"}
            ]
        }

        self.purchase_orders[po_number] = po_record
        self._persist_po(po_record)
        return po_record

    def advance_po_status(self, po_number: str, new_status: str, actor: str = "Admin") -> Dict[str, Any]:
        """Advances PO status along statutory compliance lifecycle."""
        po = self._load_po_if_present(po_number)
        if not po:
            return {"success": False, "error": f"PO {po_number} not found"}

        valid_transitions = {
            "DRAFT": ["ISSUED", "CANCELLED"],
            "ISSUED": ["ACKNOWLEDGED", "IN_TRANSIT", "CANCELLED"],
            "ACKNOWLEDGED": ["IN_TRANSIT", "CANCELLED"],
            "IN_TRANSIT": ["RECEIVED"],
            "RECEIVED": ["QC_PASSED", "QC_REJECTED"],
            "QC_PASSED": ["STOCKED_IN_WAREHOUSE"],
            "QC_REJECTED": ["RETURNED_TO_VENDOR"]
        }

        current_status = po["status"]
        allowed = valid_transitions.get(current_status, [])
        if new_status not in allowed:
            return {
                "success": False,
                "error": f"Invalid status transition from {current_status} to {new_status}. Allowed: {allowed}"
            }

        po["status"] = new_status
        po["audit_trail"].append({
            "timestamp": datetime.now().isoformat(),
            "action": f"STATUS_CHANGED_TO_{new_status}",
            "actor": actor
        })
        self._persist_po(po)

        return {
            "success": True,
            "po_number": po_number,
            "previous_status": current_status,
            "new_status": new_status,
            "audit_trail": po["audit_trail"]
        }


# Global singleton instance
inventory_procurement_service = InventoryProcurementService()
