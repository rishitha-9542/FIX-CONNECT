"""
FIXCONNECT - Spare Parts Inventory & Compatibility Service (backend/services/inventory_service.py)
Manages spare parts catalog, OEM appliance model compatibility matrix,
real-time warehouse stock allocation, warranty terms, and transparent pricing index.
STRICT ZERO EXTERNAL API DEPENDENCY.
"""

import json
import re
from typing import Dict, List, Optional, Tuple, Any
from flask import has_app_context


class SparePart:
    def __init__(
        self,
        part_id: str,
        name: str,
        category: str,
        sku: str,
        base_price: float,
        gst_percent: float = 18.0,
        warranty_days: int = 90,
        stock_quantity: int = 10,
        compatible_brands: Optional[List[str]] = None,
        compatible_models: Optional[List[str]] = None,
        is_oem_certified: bool = True,
        description: str = ""
    ):
        self.part_id = part_id
        self.name = name
        self.category = category
        self.sku = sku
        self.base_price = float(base_price)
        self.gst_percent = float(gst_percent)
        self.warranty_days = warranty_days
        self.stock_quantity = stock_quantity
        self.compatible_brands = compatible_brands or []
        self.compatible_models = compatible_models or []
        self.is_oem_certified = is_oem_certified
        self.description = description

    @property
    def total_price(self) -> float:
        return round(self.base_price * (1 + self.gst_percent / 100), 2)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "part_id": self.part_id,
            "name": self.name,
            "category": self.category,
            "sku": self.sku,
            "base_price": self.base_price,
            "gst_percent": self.gst_percent,
            "gst_amount": round(self.base_price * (self.gst_percent / 100), 2),
            "total_price": self.total_price,
            "warranty_days": self.warranty_days,
            "stock_quantity": self.stock_quantity,
            "in_stock": self.stock_quantity > 0,
            "compatible_brands": self.compatible_brands,
            "compatible_models": self.compatible_models,
            "is_oem_certified": self.is_oem_certified,
            "description": self.description
        }


class InventoryService:
    """
    Spare Parts Catalog & Appliance Hardware Compatibility Engine.
    Pre-loaded with authentic components across Vijayawada regional warehouses.
    """

    _catalog: Dict[str, SparePart] = {}
    _reservations: Dict[str, List[Dict[str, Any]]] = {}

    @classmethod
    def initialize_catalog(cls):
        """Seeds catalog with authentic spare parts for all 6 appliance categories."""
        parts_data = [
            # 1. Washing Machine Parts
            SparePart(
                part_id="PRT-WM-001",
                name="Dual Solenoid Water Inlet Valve 220V",
                category="Washing Machine",
                sku="VAL-WM-SOL-220",
                base_price=750.0,
                warranty_days=180,
                stock_quantity=45,
                compatible_brands=["Samsung", "LG", "Whirlpool", "IFB", "Bosch"],
                compatible_models=["Front Load 6kg-9kg", "Top Load Digital Inverter"],
                description="High pressure water intake valve with dual solenoid coils and fine mesh debris filter."
            ),
            SparePart(
                part_id="PRT-WM-002",
                name="Direct Drive Drain Pump Motor 30W",
                category="Washing Machine",
                sku="PMP-WM-DRN-30W",
                base_price=950.0,
                warranty_days=180,
                stock_quantity=32,
                compatible_brands=["Samsung", "LG", "Whirlpool", "Godrej"],
                compatible_models=["All automatic top/front load washing machines"],
                description="Magnetic impeller wastewater evacuation pump with thermal overload cut-off."
            ),
            SparePart(
                part_id="PRT-WM-003",
                name="Heavy Duty Tub Suspension Shock Absorbers (Pair)",
                category="Washing Machine",
                sku="SHK-WM-ABS-PR",
                base_price=680.0,
                warranty_days=90,
                stock_quantity=28,
                compatible_brands=["Samsung", "LG", "Bosch", "IFB"],
                compatible_models=["Front load washing machine dampening struts 100N"],
                description="Friction piston dampers to eliminate severe shaking and thumping vibration in spin cycle."
            ),

            # 2. Refrigerator Parts
            SparePart(
                part_id="PRT-RF-001",
                name="Inverter Compressor PTC Starter Relay & OLP Set",
                category="Refrigerator",
                sku="RLY-RF-PTC-OLP",
                base_price=450.0,
                warranty_days=90,
                stock_quantity=60,
                compatible_brands=["Samsung", "LG", "Whirlpool", "Haier", "Godrej"],
                compatible_models=["Single door & double door frost-free refrigerators"],
                description="Solid state ceramic PTC relay with bimetal overload protector switch."
            ),
            SparePart(
                part_id="PRT-RF-002",
                name="Frost-Free Evaporator Defrost Bi-Metal Thermostat & Fuse",
                category="Refrigerator",
                sku="THM-RF-DEF-FUS",
                base_price=380.0,
                warranty_days=90,
                stock_quantity=50,
                compatible_brands=["Samsung", "LG", "Whirlpool", "Panasonic"],
                compatible_models=["Frost-free bottom & top freezer compartments"],
                description="Hermetically sealed defrost termination bimetal thermostat with 72C thermal fuse."
            ),
            SparePart(
                part_id="PRT-RF-003",
                name="DC 12V Condenser Cooling Fan Motor 2.5W",
                category="Refrigerator",
                sku="FAN-RF-MOT-12V",
                base_price=820.0,
                warranty_days=180,
                stock_quantity=24,
                compatible_brands=["LG", "Samsung", "Whirlpool"],
                compatible_models=["Multi-airflow inverter refrigerator models"],
                description="Brushless DC cooling fan motor with rubber vibration dampening mount."
            ),

            # 3. Air Conditioner Parts
            SparePart(
                part_id="PRT-AC-001",
                name="Dual Run Compressor Motor Capacitor (45uF + 5uF)",
                category="Air Conditioner",
                sku="CAP-AC-RUN-45U",
                base_price=550.0,
                warranty_days=180,
                stock_quantity=75,
                compatible_brands=["Voltas", "Daikin", "LG", "Blue Star", "Hitachi", "Carrier"],
                compatible_models=["1.0 Ton, 1.5 Ton, 2.0 Ton Split & Window ACs"],
                description="Metallized polypropylene film motor capacitor with pressure relief safety burst disk."
            ),
            SparePart(
                part_id="PRT-AC-002",
                name="Universal Indoor Blower Cross-Flow Fan Motor 3-Speed",
                category="Air Conditioner",
                sku="MOT-AC-BLW-3SP",
                base_price=1450.0,
                warranty_days=180,
                stock_quantity=18,
                compatible_brands=["Voltas", "LG", "Samsung", "Blue Star", "Lloyd"],
                compatible_models=["Split AC indoor units 1.0 to 1.5 Ton"],
                description="Pure copper winding indoor blower motor with hall effect speed sensor feedback."
            ),

            # 4. Television Parts
            SparePart(
                part_id="PRT-TV-001",
                name="Full HD 32-43 Inch Edge-Lit Aluminum Backlight Strip Set",
                category="Television",
                sku="LED-TV-STR-SET",
                base_price=1100.0,
                warranty_days=180,
                stock_quantity=30,
                compatible_brands=["Sony", "Samsung", "LG", "Mi", "TCL", "OnePlus"],
                compatible_models=["32 inch, 40 inch, 43 inch Smart LED TVs"],
                description="Optical lens diffusing LED strip set with thermal adhesive backing for heat dissipation."
            ),
            SparePart(
                part_id="PRT-TV-002",
                name="Universal Smart Android LED TV Main Motherboard (4K 55-65)",
                category="Television",
                sku="PCB-TV-MBD-4K",
                base_price=2800.0,
                warranty_days=180,
                stock_quantity=14,
                compatible_brands=["Sony", "Samsung", "Mi", "Vu", "TCL"],
                compatible_models=["Ultra HD 4K Android smart televisions"],
                description="Quad-core processing mainboard with Wi-Fi, Bluetooth, HDMI, and LVDS display outputs."
            ),

            # 5. Laptop & Computer Parts
            SparePart(
                part_id="PRT-LP-001",
                name="NVMe M.2 512GB High Speed Solid State Drive",
                category="Laptop",
                sku="SSD-LP-512-NVM",
                base_price=2400.0,
                warranty_days=365,
                stock_quantity=40,
                compatible_brands=["Dell", "HP", "Lenovo", "Asus", "Acer", "Apple"],
                compatible_models=["PCIe Gen3/Gen4 laptop and desktop motherboards"],
                description="PCIe NVMe SSD with 3500MB/s sequential read and write speeds."
            ),
            SparePart(
                part_id="PRT-LP-002",
                name="Ultra-Thin 15.6 Inch IPS Full HD 30-Pin Display Panel",
                category="Laptop",
                sku="SCR-LP-156-FHD",
                base_price=3600.0,
                warranty_days=180,
                stock_quantity=12,
                compatible_brands=["Dell", "HP", "Lenovo", "Asus", "Acer"],
                compatible_models=["15.6 inch slim bezel non-touch laptops"],
                description="1920x1080 resolution anti-glare IPS matte display panel with EDP 30-pin connector."
            ),

            # 6. Microwave Oven Parts
            SparePart(
                part_id="PRT-MW-001",
                name="Universal Microwave High-Voltage Magnetron 2M214",
                category="Microwave",
                sku="MAG-MW-2M214",
                base_price=1350.0,
                warranty_days=180,
                stock_quantity=22,
                compatible_brands=["LG", "Samsung", "IFB", "Panasonic", "Godrej"],
                compatible_models=["Solo and Convection microwave ovens 800W-1000W"],
                description="Microwave radiation tube emitter with vacuum copper cavity and cooling fins."
            )
        ]

        for p in parts_data:
            cls._catalog[p.part_id] = p

        cls._ensure_catalog_synced_to_db(parts_data)

    @classmethod
    def _ensure_catalog_synced_to_db(cls, default_parts: List[SparePart]) -> None:
        if not has_app_context():
            return
        from backend.extensions import db
        from backend.models.inventory_operations import SparePartRecord

        if SparePartRecord.query.count() > 0:
            return
        for p in default_parts:
            db.session.add(SparePartRecord(
                part_id=p.part_id,
                name=p.name,
                category=p.category,
                sku=p.sku,
                base_price=p.base_price,
                gst_percent=p.gst_percent,
                warranty_days=p.warranty_days,
                stock_quantity=p.stock_quantity,
                reorder_threshold=10,
                compatible_brands_json=json.dumps(p.compatible_brands),
                compatible_models_json=json.dumps(p.compatible_models),
                is_oem_certified=p.is_oem_certified,
                description=p.description,
            ))
        db.session.commit()

    @classmethod
    def _ensure_ready(cls) -> None:
        if not cls._catalog:
            cls.initialize_catalog()
        elif has_app_context():
            cls._ensure_catalog_synced_to_db(list(cls._catalog.values()))

    @classmethod
    def get_part(cls, part_id: str) -> Optional[Dict[str, Any]]:
        cls._ensure_ready()
        if has_app_context():
            from backend.extensions import db
            from backend.models.inventory_operations import SparePartRecord
            row = db.session.get(SparePartRecord, part_id)
            return row.to_dict() if row else None
        part = cls._catalog.get(part_id)
        return part.to_dict() if part else None

    @classmethod
    def list_parts(
        cls,
        category: Optional[str] = None,
        brand: Optional[str] = None,
        in_stock_only: bool = False,
        query: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        cls._ensure_ready()
        if has_app_context():
            from backend.models.inventory_operations import SparePartRecord
            results = [r.to_dict() for r in SparePartRecord.query.order_by(SparePartRecord.part_id.asc()).all()]
        else:
            results = [p.to_dict() for p in cls._catalog.values()]

        if category:
            cat_clean = category.lower().strip()
            results = [p for p in results if cat_clean in p['category'].lower()]

        if brand:
            brand_clean = brand.lower().strip()
            results = [
                p for p in results
                if any(brand_clean in b.lower() for b in p['compatible_brands'])
            ]

        if in_stock_only:
            results = [p for p in results if int(p['stock_quantity']) > 0]

        if query:
            q = query.lower().strip()
            results = [
                p for p in results
                if q in p['name'].lower() or q in p['sku'].lower() or q in p['description'].lower()
            ]

        return results

    @classmethod
    def check_compatibility(cls, part_id: str, brand: str, model: str = "") -> Dict[str, Any]:
        """Checks if a specified spare part is verified compatible with customer's device."""
        part = cls.get_part(part_id)
        if not part:
            return {"compatible": False, "reason": "Part not found"}

        brand_clean = brand.lower().strip()
        brand_match = any(brand_clean in b.lower() for b in part['compatible_brands'])

        model_match = True
        compat_models = part['compatible_models']
        if model and compat_models:
            model_clean = model.lower().strip()
            model_words = [w for w in re.findall(r'[a-zA-Z0-9]+', model_clean) if len(w) >= 3]
            model_match = any(
                model_clean in m.lower() or
                m.lower() in model_clean or
                any(w in m.lower() for w in model_words) or
                "all" in m.lower() or
                "universal" in m.lower()
                for m in compat_models
            ) or len(compat_models) == 0

        is_compatible = brand_match and (model_match or not model)

        return {
            "part_id": part['part_id'],
            "part_name": part['name'],
            "target_brand": brand,
            "target_model": model,
            "is_compatible": is_compatible,
            "confidence_score": 0.95 if is_compatible else 0.20,
            "notes": "Verified OEM specification match" if is_compatible else "Manufacturer mismatch warning"
        }

    @classmethod
    def reserve_part(cls, booking_id: str, part_id: str, quantity: int = 1, user_id: Optional[int] = None) -> Tuple[bool, str]:
        """Reserves a spare part from warehouse stock for an ongoing repair job."""
        cls._ensure_ready()
        if quantity <= 0:
            return False, "Reservation quantity must be at least 1"

        if has_app_context():
            from backend.extensions import db
            from backend.models.inventory_operations import SparePartRecord, PartReservationRecord, InventoryAdjustmentLog

            row = db.session.get(SparePartRecord, part_id)
            if not row:
                return False, f"Part '{part_id}' not found"
            if row.stock_quantity < quantity:
                return False, f"Insufficient stock for '{row.name}'. Available: {row.stock_quantity}"

            prev_qty = int(row.stock_quantity)
            row.stock_quantity = prev_qty - quantity
            row_dict = row.to_dict()

            db.session.add(PartReservationRecord(
                booking_id=str(booking_id),
                part_id=row.part_id,
                part_name=row.name,
                quantity=quantity,
                unit_price=row_dict['total_price'],
                status='RESERVED',
                reserved_by_user_id=user_id,
            ))
            db.session.add(InventoryAdjustmentLog(
                part_id=row.part_id,
                delta_quantity=-quantity,
                previous_quantity=prev_qty,
                new_quantity=int(row.stock_quantity),
                reason=f"Reserved for booking {booking_id}",
                actor_user_id=user_id,
            ))
            db.session.commit()
            return True, f"Reserved {quantity}x '{row.name}' for booking {booking_id}"

        part = cls._catalog.get(part_id)
        if not part:
            return False, f"Part '{part_id}' not found"

        if part.stock_quantity < quantity:
            return False, f"Insufficient stock for '{part.name}'. Available: {part.stock_quantity}"

        part.stock_quantity -= quantity
        reservations = cls._reservations.setdefault(booking_id, [])
        reservations.append({
            "part_id": part.part_id,
            "name": part.name,
            "quantity": quantity,
            "unit_price": part.total_price
        })

        return True, f"Reserved {quantity}x '{part.name}' for booking {booking_id}"

    @classmethod
    def release_part_reservation(cls, booking_id: str, part_id: str, user_id: Optional[int] = None) -> Tuple[bool, str]:
        """Releases reserved part stock back into inventory upon cancellation or job deferment."""
        cls._ensure_ready()
        if has_app_context():
            from backend.extensions import db
            from backend.models.inventory_operations import SparePartRecord, PartReservationRecord, InventoryAdjustmentLog

            res_rows = PartReservationRecord.query.filter_by(
                booking_id=str(booking_id),
                part_id=part_id,
                status='RESERVED',
            ).all()
            if not res_rows:
                return False, f"No active reservation for part '{part_id}' on booking '{booking_id}'."

            restored = sum(int(r.quantity) for r in res_rows)
            for r in res_rows:
                r.status = 'RELEASED'

            part = db.session.get(SparePartRecord, part_id)
            if part is not None:
                prev_qty = int(part.stock_quantity)
                part.stock_quantity = prev_qty + restored
                db.session.add(InventoryAdjustmentLog(
                    part_id=part.part_id,
                    delta_quantity=restored,
                    previous_quantity=prev_qty,
                    new_quantity=int(part.stock_quantity),
                    reason=f"Released reservation from booking {booking_id}",
                    actor_user_id=user_id,
                ))
            db.session.commit()
            return True, f"Released {restored} unit(s) of '{part_id}' back into inventory."

        return False, "No active reservation found."

    @classmethod
    def get_booking_reservations(cls, booking_id: str) -> List[Dict[str, Any]]:
        cls._ensure_ready()
        if has_app_context():
            from backend.models.inventory_operations import PartReservationRecord
            rows = PartReservationRecord.query.filter_by(booking_id=str(booking_id)).all()
            return [r.to_dict() for r in rows]
        return list(cls._reservations.get(booking_id, []))

    @classmethod
    def adjust_stock(cls, part_id: str, delta_quantity: int, reason: str, actor_user_id: Optional[int] = None) -> Tuple[bool, Dict[str, Any] | str]:
        """Manually restocks or adjusts spare-part stock quantity with full audit logging."""
        cls._ensure_ready()
        from backend.extensions import db
        from backend.models.inventory_operations import SparePartRecord, InventoryAdjustmentLog

        part = db.session.get(SparePartRecord, part_id)
        if not part:
            return False, f"Part '{part_id}' not found."
        prev_qty = int(part.stock_quantity)
        new_qty = prev_qty + int(delta_quantity)
        if new_qty < 0:
            return False, f"Adjustment would make stock negative ({new_qty})."

        part.stock_quantity = new_qty
        log = InventoryAdjustmentLog(
            part_id=part.part_id,
            delta_quantity=int(delta_quantity),
            previous_quantity=prev_qty,
            new_quantity=new_qty,
            reason=reason or "Admin inventory stock adjustment",
            actor_user_id=actor_user_id,
        )
        db.session.add(log)
        db.session.commit()
        return True, {'part': part.to_dict(), 'adjustment': log.to_dict()}

    @classmethod
    def create_part(cls, data: Dict[str, Any]) -> Tuple[bool, Dict[str, Any] | str]:
        """Registers a new OEM spare part SKU into the SQLite catalog."""
        cls._ensure_ready()
        from backend.extensions import db
        from backend.models.inventory_operations import SparePartRecord

        part_id = str(data.get('part_id') or '').strip().upper()
        sku = str(data.get('sku') or '').strip().upper()
        name = str(data.get('name') or '').strip()
        category = str(data.get('category') or '').strip()
        if not part_id or not sku or not name or not category:
            return False, "part_id, sku, name, and category are required."
        if db.session.get(SparePartRecord, part_id) or SparePartRecord.query.filter_by(sku=sku).first():
            return False, f"Spare part '{part_id}' or SKU '{sku}' already exists."

        try:
            base_price = float(data.get('base_price'))
            stock_qty = int(data.get('stock_quantity', 0))
            reorder = int(data.get('reorder_threshold', 10))
        except (TypeError, ValueError):
            return False, "base_price, stock_quantity, and reorder_threshold must be numeric."
        if base_price <= 0 or stock_qty < 0 or reorder < 0:
            return False, "base_price must be positive and stock quantities cannot be negative."

        rec = SparePartRecord(
            part_id=part_id,
            name=name,
            category=category,
            sku=sku,
            base_price=base_price,
            gst_percent=float(data.get('gst_percent', 18.0)),
            warranty_days=int(data.get('warranty_days', 90)),
            stock_quantity=stock_qty,
            reorder_threshold=reorder,
            compatible_brands_json=json.dumps(data.get('compatible_brands') or []),
            compatible_models_json=json.dumps(data.get('compatible_models') or []),
            is_oem_certified=bool(data.get('is_oem_certified', True)),
            description=str(data.get('description') or ''),
        )
        db.session.add(rec)
        db.session.commit()
        return True, rec.to_dict()

    @classmethod
    def get_low_stock_parts(cls, threshold_override: Optional[int] = None) -> List[Dict[str, Any]]:
        """Returns spare parts at or below their Reorder Point (ROP) threshold."""
        parts = cls.list_parts()
        if threshold_override is not None:
            return [p for p in parts if int(p['stock_quantity']) <= int(threshold_override)]
        return [p for p in parts if int(p['stock_quantity']) <= int(p.get('reorder_threshold', 10))]
