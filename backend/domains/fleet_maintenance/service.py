"""
FIXCONNECT - Fleet Maintenance Business Service
"""

import uuid

from backend.domains.fleet_maintenance.fleet_engine import (
    compute_ev_reimbursement,
    evaluate_vehicle_compliance,
)
from backend.domains.fleet_maintenance.models import (
    EvChargeSession,
    TechnicianVehicle,
    VehicleComplianceAlert,
    VehicleServiceLog,
)
from backend.domains.fleet_maintenance.validators import (
    VALID_SERVICE_TYPES,
    FleetError,
    validate_vehicle_payload,
)
from backend.extensions import db


class FleetMaintenanceService:

    @staticmethod
    def get_overview() -> dict:
        vehicles = TechnicianVehicle.query.order_by(TechnicianVehicle.id.desc()).limit(50).all()
        logs = VehicleServiceLog.query.order_by(VehicleServiceLog.id.desc()).limit(50).all()
        charges = EvChargeSession.query.order_by(EvChargeSession.id.desc()).limit(50).all()
        alerts = VehicleComplianceAlert.query.order_by(VehicleComplianceAlert.id.desc()).limit(50).all()
        return {
            'kpis': {
                'fleet_size': len(vehicles),
                'grounded_vehicles': sum(1 for v in vehicles if v.compliance_status == 'GROUNDED'),
                'open_alerts': sum(1 for a in alerts if not a.resolved),
                'ev_reimbursed_inr': round(sum(float(c.reimbursable_inr) for c in charges if c.approved), 2),
                'maintenance_spend_inr': round(sum(float(l.cost_inr) for l in logs), 2),
            },
            'vehicles': [v.to_dict() for v in vehicles],
            'service_logs': [l.to_dict() for l in logs],
            'charge_sessions': [c.to_dict() for c in charges],
            'alerts': [a.to_dict() for a in alerts],
        }

    @staticmethod
    def register_vehicle(payload: dict, as_of_iso: str | None = None) -> dict:
        data = validate_vehicle_payload(payload)
        if TechnicianVehicle.query.filter_by(vehicle_reg=data['vehicle_reg']).first():
            raise FleetError(f"Vehicle '{data['vehicle_reg']}' already registered", 409)
        status, breaches = evaluate_vehicle_compliance(data['insurance_expiry'], data['puc_expiry'], as_of_iso)
        veh = TechnicianVehicle(
            vehicle_reg=data['vehicle_reg'],
            technician_id=data['technician_id'],
            vehicle_type=data['vehicle_type'],
            odometer_km=data['odometer_km'],
            insurance_expiry=data['insurance_expiry'],
            puc_expiry=data['puc_expiry'],
            compliance_status=status,
        )
        db.session.add(veh)
        db.session.flush()
        for code in breaches:
            db.session.add(VehicleComplianceAlert(
                alert_ref=f"FLT-{uuid.uuid4().hex[:10].upper()}",
                vehicle_id=veh.id,
                alert_code=code,
                due_date=data['insurance_expiry'],
                resolved=False,
            ))
        db.session.commit()
        return veh.to_dict()

    @staticmethod
    def log_service(vehicle_id: int, service_type: str, odometer_km: int, cost_inr: float) -> dict:
        veh = db.session.get(TechnicianVehicle, vehicle_id)
        if not veh:
            raise FleetError("Vehicle not found", 404)
        stype = str(service_type or 'PERIODIC').upper().strip()
        if stype not in VALID_SERVICE_TYPES:
            raise FleetError(f"Unsupported service_type '{stype}'", 400)
        if odometer_km < veh.odometer_km or cost_inr < 0:
            raise FleetError("Odometer cannot roll back and cost cannot be negative", 422)
        veh.odometer_km = int(odometer_km)
        log = VehicleServiceLog(
            service_ref=f"SRV-{uuid.uuid4().hex[:10].upper()}",
            vehicle_id=veh.id,
            service_type=stype,
            odometer_at_service_km=int(odometer_km),
            cost_inr=round(float(cost_inr), 2),
            next_due_km=int(odometer_km) + 3000,
        )
        db.session.add(log)
        db.session.commit()
        return log.to_dict()

    @staticmethod
    def log_ev_charge(vehicle_id: int, kwh_consumed: float) -> dict:
        veh = db.session.get(TechnicianVehicle, vehicle_id)
        if not veh:
            raise FleetError("Vehicle not found", 404)
        if float(kwh_consumed) <= 0:
            raise FleetError("kwh_consumed must be positive", 400)
        session = EvChargeSession(
            session_ref=f"CHG-{uuid.uuid4().hex[:10].upper()}",
            vehicle_id=veh.id,
            kwh_consumed=round(float(kwh_consumed), 2),
            reimbursable_inr=compute_ev_reimbursement(kwh_consumed),
            approved=veh.compliance_status != 'GROUNDED',
        )
        db.session.add(session)
        db.session.commit()
        return session.to_dict()
