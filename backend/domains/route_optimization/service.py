"""
FIXCONNECT - Route Optimization Service Layer
"""

import csv
import io
import uuid

from backend.extensions import db
from backend.domains.route_optimization.models import (
    DispatchWavePlan,
    TechnicianRouteStop,
    EmergencySlotInsertion,
    MileageFuelClaim,
)
from backend.domains.route_optimization.validators import (
    ALLOWED_CLAIM_DECISIONS,
    ALLOWED_STOP_STATUSES,
    RouteNotFoundError,
    RouteValidationError,
    validate_coordinates,
    validate_mileage_payload,
    validate_stop_payload,
    validate_wave_payload,
)
from backend.domains.route_optimization.vrp_solver_engine import (
    FUEL_RATE_INR_PER_KM,
    compute_leg_schedule,
    evaluate_best_insertion,
    solve_nearest_neighbor_and_2opt,
)


def _gen_ref(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:10].upper()}"


class RouteOptimizationService:

    @staticmethod
    def _recalculate_wave(wave: DispatchWavePlan) -> list[dict]:
        stops = TechnicianRouteStop.query.filter_by(wave_id=wave.id).all()
        by_tech = {}
        for st in stops:
            by_tech.setdefault(st.technician_id, []).append(st)

        depot = (float(wave.depot_lat), float(wave.depot_lon))
        grand_km = 0.0
        grand_min = 0.0
        grand_fuel = 0.0
        grand_co2 = 0.0
        updated_dicts = []

        for tech_id, tech_stops in sorted(by_tech.items()):
            raw = [
                {
                    'id': s.id,
                    'latitude': s.latitude,
                    'longitude': s.longitude,
                    'service_duration_min': s.service_duration_min,
                }
                for s in tech_stops
            ]
            ordered = solve_nearest_neighbor_and_2opt(depot, raw)
            scheduled, summary = compute_leg_schedule(depot, ordered, wave.shift_window)
            by_id = {row['id']: row for row in scheduled}

            for s in tech_stops:
                meta = by_id[s.id]
                s.stop_sequence = meta['stop_sequence']
                s.leg_distance_km = meta['leg_distance_km']
                s.leg_drive_min = meta['leg_drive_min']
                s.planned_eta = meta['planned_eta']
                updated_dicts.append(s.to_dict())

            grand_km += summary['total_distance_km']
            grand_min += summary['estimated_drive_min']
            grand_fuel += summary['fuel_budget_inr']
            grand_co2 += summary['co2_kg_estimate']

        wave.total_distance_km = round(grand_km, 2)
        wave.estimated_drive_min = round(grand_min, 1)
        wave.fuel_budget_inr = round(grand_fuel, 2)
        wave.co2_kg_estimate = round(grand_co2, 3)
        return sorted(updated_dicts, key=lambda x: (x['technician_id'], x['stop_sequence']))

    @staticmethod
    def create_wave(payload: dict, user_id: int | None = None) -> dict:
        clean = validate_wave_payload(payload)
        wave = DispatchWavePlan(
            wave_code=_gen_ref('WAVE'),
            service_date=clean['service_date'],
            zone_name=clean['zone_name'],
            shift_window=clean['shift_window'],
            depot_lat=clean['depot_lat'],
            depot_lon=clean['depot_lon'],
            status='DRAFT',
            created_by_user_id=user_id,
        )
        db.session.add(wave)
        db.session.commit()
        return wave.to_dict()

    @staticmethod
    def list_waves(status: str | None = None) -> list[dict]:
        query = DispatchWavePlan.query
        if status:
            query = query.filter_by(status=status.strip().upper())
        return [w.to_dict() for w in query.order_by(DispatchWavePlan.id.desc()).all()]

    @staticmethod
    def add_stop_and_optimize(wave_id: int, payload: dict) -> dict:
        wave = db.session.get(DispatchWavePlan, int(wave_id))
        if not wave:
            raise RouteNotFoundError(f"Wave #{wave_id} not found")
        clean = validate_stop_payload(payload)

        stop = TechnicianRouteStop(
            stop_ref=_gen_ref('STP'),
            wave_id=wave.id,
            technician_id=clean['technician_id'],
            booking_id=clean['booking_id'],
            customer_area=clean['customer_area'],
            latitude=clean['latitude'],
            longitude=clean['longitude'],
            service_duration_min=clean['service_duration_min'],
        )
        db.session.add(stop)
        db.session.flush()

        ordered = RouteOptimizationService._recalculate_wave(wave)
        wave.status = 'OPTIMIZED'
        db.session.commit()
        return {'wave': wave.to_dict(), 'stops': ordered}

    @staticmethod
    def optimize_wave(wave_id: int) -> dict:
        wave = db.session.get(DispatchWavePlan, int(wave_id))
        if not wave:
            raise RouteNotFoundError(f"Wave #{wave_id} not found")
        ordered = RouteOptimizationService._recalculate_wave(wave)
        wave.status = 'OPTIMIZED'
        db.session.commit()
        return {'wave': wave.to_dict(), 'stops': ordered}

    @staticmethod
    def update_stop_status(stop_id: int, status: str) -> dict:
        stop = db.session.get(TechnicianRouteStop, int(stop_id))
        if not stop:
            raise RouteNotFoundError(f"Stop #{stop_id} not found")
        normalized = str(status or '').strip().upper()
        if normalized not in ALLOWED_STOP_STATUSES:
            raise RouteValidationError(f"Invalid stop status '{status}'")
        stop.status = normalized
        db.session.commit()
        return stop.to_dict()

    @staticmethod
    def propose_emergency_insertion(wave_id: int, payload: dict) -> dict:
        wave = db.session.get(DispatchWavePlan, int(wave_id))
        if not wave:
            raise RouteNotFoundError(f"Wave #{wave_id} not found")

        booking_id = str(payload.get('booking_id') or '').strip()
        if len(booking_id) < 3:
            raise RouteValidationError("booking_id is required")
        lat, lon = validate_coordinates(payload.get('latitude'), payload.get('longitude'))
        urgency = str(payload.get('urgency_tier') or 'HIGH').strip().upper()

        stops = (
            TechnicianRouteStop.query
            .filter_by(wave_id=wave.id)
            .order_by(TechnicianRouteStop.technician_id.asc(), TechnicianRouteStop.stop_sequence.asc())
            .all()
        )
        if not stops:
            raise RouteValidationError("Wave has no scheduled technician stops to evaluate insertion")

        by_tech = {}
        for s in stops:
            by_tech.setdefault(s.technician_id, []).append({'latitude': s.latitude, 'longitude': s.longitude})

        best = evaluate_best_insertion((wave.depot_lat, wave.depot_lon), by_tech, lat, lon, wave.shift_window)
        ins = EmergencySlotInsertion(
            insertion_ref=_gen_ref('EMG'),
            wave_id=wave.id,
            booking_id=booking_id[:32],
            recommended_technician_id=best['recommended_technician_id'],
            insert_at_sequence=best['insert_at_sequence'],
            marginal_detour_km=best['marginal_detour_km'],
            marginal_delay_min=best['marginal_delay_min'],
            urgency_tier=urgency[:20],
            decision='PROPOSED',
        )
        db.session.add(ins)
        db.session.commit()
        return ins.to_dict()

    @staticmethod
    def submit_mileage_claim(wave_id: int, payload: dict) -> dict:
        wave = db.session.get(DispatchWavePlan, int(wave_id))
        if not wave:
            raise RouteNotFoundError(f"Wave #{wave_id} not found")
        clean = validate_mileage_payload(payload)

        tech_stops = TechnicianRouteStop.query.filter_by(wave_id=wave.id, technician_id=clean['technician_id']).all()
        planned_km = round(sum(float(s.leg_distance_km or 0.0) for s in tech_stops), 2)
        denom = max(1.0, planned_km)
        variance_pct = round(((clean['claimed_distance_km'] - planned_km) / denom) * 100.0, 1)
        status = 'FLAGGED' if abs(variance_pct) > 25.0 and planned_km > 0.0 else 'PENDING'
        payout = round(clean['claimed_distance_km'] * FUEL_RATE_INR_PER_KM, 2)

        claim = MileageFuelClaim(
            claim_ref=_gen_ref('MLG'),
            wave_id=wave.id,
            technician_id=clean['technician_id'],
            odometer_start_km=clean['odometer_start_km'],
            odometer_end_km=clean['odometer_end_km'],
            claimed_distance_km=clean['claimed_distance_km'],
            planned_distance_km=planned_km,
            variance_pct=variance_pct,
            reimbursement_inr=payout,
            status=status,
        )
        db.session.add(claim)
        db.session.commit()
        return claim.to_dict()

    @staticmethod
    def decide_mileage_claim(claim_id: int, decision: str, note: str = '') -> dict:
        claim = db.session.get(MileageFuelClaim, int(claim_id))
        if not claim:
            raise RouteNotFoundError(f"Mileage claim #{claim_id} not found")
        normalized = str(decision or '').strip().upper()
        if normalized not in ALLOWED_CLAIM_DECISIONS:
            raise RouteValidationError(f"Invalid claim decision '{decision}'")
        claim.status = normalized
        claim.reviewer_note = str(note or '').strip()[:255] or None
        db.session.commit()
        return claim.to_dict()

    @staticmethod
    def get_dispatch_overview() -> dict:
        waves = DispatchWavePlan.query.order_by(DispatchWavePlan.id.desc()).all()
        claims = MileageFuelClaim.query.order_by(MileageFuelClaim.id.desc()).all()
        stops_count = TechnicianRouteStop.query.count()
        total_km = round(sum(float(w.total_distance_km or 0.0) for w in waves), 2)
        total_fuel = round(sum(float(w.fuel_budget_inr or 0.0) for w in waves), 2)

        return {
            'total_waves': len(waves),
            'total_stops_planned': stops_count,
            'total_distance_km': total_km,
            'total_fuel_budget_inr': total_fuel,
            'flagged_mileage_claims': sum(1 for c in claims if c.status == 'FLAGGED'),
            'waves': [w.to_dict() for w in waves[:15]],
            'claims': [c.to_dict() for c in claims[:15]],
        }

    @staticmethod
    def export_waves_csv() -> str:
        waves = DispatchWavePlan.query.order_by(DispatchWavePlan.id.desc()).all()
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(['wave_code', 'service_date', 'zone_name', 'shift_window', 'total_distance_km', 'estimated_drive_min', 'fuel_budget_inr', 'status'])
        for w in waves:
            writer.writerow([
                w.wave_code, w.service_date, w.zone_name, w.shift_window,
                round(float(w.total_distance_km or 0.0), 2), round(float(w.estimated_drive_min or 0.0), 1),
                float(w.fuel_budget_inr or 0.0), w.status,
            ])
        return buf.getvalue()
