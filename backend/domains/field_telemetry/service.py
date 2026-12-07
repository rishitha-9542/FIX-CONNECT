"""
FIXCONNECT - Field Telemetry, Geo-Fence Check-In & Safety Checklists Service Layer
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import uuid4

from backend.extensions import db
from backend.models.booking import Booking
from backend.models.user import Technician
from backend.domains.field_telemetry.geo_eta_engine import (
    bearing_to_compass,
    calculate_bearing_degrees,
    calculate_haversine_km,
    check_geofence_containment,
    detect_route_deviation,
    find_matching_geofence,
    forecast_eta_drift,
    infer_traffic_band,
    score_sla_breach_risk,
)
from backend.domains.field_telemetry.models import (
    CHECKLIST_STATUSES,
    TRAFFIC_BANDS,
    EtaDriftForecast,
    OnSiteSafetyChecklist,
    TechnicianCheckinPing,
    TelemetryGeofenceZone,
)
from backend.domains.field_telemetry.validators import (
    FieldTelemetryConflictError,
    FieldTelemetryError,
    FieldTelemetryNotFoundError,
    FieldTelemetryValidationError,
    validate_booking_id,
    validate_checkin_ping_payload,
    validate_coordinates,
    validate_safety_audit_payload,
    validate_safety_checklist_payload,
    validate_stage_transition,
    validate_zone_create_payload,
    validate_zone_update_payload,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _new_ref(prefix: str) -> str:
    return f"{prefix}-{uuid4().hex[:10].upper()}"


class FieldTelemetryService:
    """Service coordinating geo-fence zones, GPS check-in pings, ETA drift, and safety checklists."""

    @staticmethod
    def _get_zone_or_404(zone_id: int) -> TelemetryGeofenceZone:
        zone = db.session.get(TelemetryGeofenceZone, zone_id)
        if not zone:
            raise FieldTelemetryNotFoundError(f"Geo-fence zone #{zone_id} not found.")
        return zone

    @staticmethod
    def _get_checklist_or_404(checklist_id: int) -> OnSiteSafetyChecklist:
        checklist = db.session.get(OnSiteSafetyChecklist, checklist_id)
        if not checklist:
            raise FieldTelemetryNotFoundError(f"Safety checklist #{checklist_id} not found.")
        return checklist

    @staticmethod
    def _assert_booking_access(booking_id: str, actor_user: Any, require_technician_owner: bool = False) -> Optional[Booking]:
        booking = db.session.get(Booking, booking_id)
        if booking is None or actor_user is None:
            return booking

        role = getattr(actor_user, 'role', None)
        if role == 'ADMIN':
            return booking
        if role == 'TECHNICIAN':
            tech_user_id = booking.technician.user_id if booking.technician else None
            if tech_user_id is not None and tech_user_id != actor_user.id:
                raise FieldTelemetryError(
                    f"Booking '{booking_id}' is assigned to another technician.",
                    status_code=403,
                )
            return booking
        if role == 'CUSTOMER':
            if require_technician_owner:
                raise FieldTelemetryError("Only technicians can perform this action.", status_code=403)
            cust_user_id = booking.customer.user_id if booking.customer else None
            if cust_user_id is not None and cust_user_id != actor_user.id:
                raise FieldTelemetryError(
                    f"You are not authorized to view telemetry for booking '{booking_id}'.",
                    status_code=403,
                )
            return booking
        return booking

    # ------------------------------------------------------------------
    # Geo-Fence Zone CRUD
    # ------------------------------------------------------------------

    @staticmethod
    def create_zone(data: Dict[str, Any], actor_user_id: Optional[int] = None) -> Dict[str, Any]:
        cleaned = validate_zone_create_payload(data)
        existing = TelemetryGeofenceZone.query.filter_by(zone_code=cleaned['zone_code']).first()
        if existing:
            raise FieldTelemetryConflictError(
                f"Geo-fence zone_code '{cleaned['zone_code']}' already exists."
            )

        zone = TelemetryGeofenceZone(
            zone_code=cleaned['zone_code'],
            zone_name=cleaned['zone_name'],
            city=cleaned['city'],
            ward_code=cleaned['ward_code'],
            center_lat=cleaned['center_lat'],
            center_lon=cleaned['center_lon'],
            radius_meters=cleaned['radius_meters'],
            sla_arrival_minutes=cleaned['sla_arrival_minutes'],
            default_traffic_band=cleaned['default_traffic_band'],
            congestion_multiplier=cleaned['congestion_multiplier'],
            active=cleaned['active'],
            created_by_user_id=actor_user_id,
        )
        db.session.add(zone)
        db.session.commit()
        return zone.to_dict()

    @staticmethod
    def list_zones(
        city: Optional[str] = None,
        active: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        query = TelemetryGeofenceZone.query
        if city and str(city).strip():
            query = query.filter(db.func.lower(TelemetryGeofenceZone.city) == str(city).strip().lower())
        if active is not None and str(active).strip() != '':
            norm = str(active).strip().lower()
            if norm in ('true', '1', 'yes'):
                query = query.filter_by(active=True)
            elif norm in ('false', '0', 'no'):
                query = query.filter_by(active=False)
            else:
                raise FieldTelemetryValidationError("active filter must be true or false.")
        rows = query.order_by(TelemetryGeofenceZone.zone_code.asc()).all()
        return [r.to_dict() for r in rows]

    @staticmethod
    def get_zone(zone_id: int) -> Dict[str, Any]:
        return FieldTelemetryService._get_zone_or_404(zone_id).to_dict()

    @staticmethod
    def update_zone(zone_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
        zone = FieldTelemetryService._get_zone_or_404(zone_id)
        cleaned = validate_zone_update_payload(data, existing_city=zone.city)
        for key, value in cleaned.items():
            setattr(zone, key, value)
        db.session.commit()
        return zone.to_dict()

    @staticmethod
    def toggle_zone(zone_id: int, active: Optional[bool] = None) -> Dict[str, Any]:
        zone = FieldTelemetryService._get_zone_or_404(zone_id)
        if active is None:
            zone.active = not bool(zone.active)
        else:
            if not isinstance(active, bool):
                raise FieldTelemetryValidationError("active must be a boolean.")
            zone.active = active
        db.session.commit()
        return zone.to_dict()

    # ------------------------------------------------------------------
    # Technician GPS Ping & Geo-Fence Entry + ETA Drift Forecast
    # ------------------------------------------------------------------

    @staticmethod
    def record_checkin_ping(
        data: Dict[str, Any],
        technician_user: Any,
        now: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        cleaned = validate_checkin_ping_payload(data)
        ts = now or _utcnow()
        booking_id = cleaned['booking_id']
        booking = FieldTelemetryService._assert_booking_access(
            booking_id,
            technician_user,
            require_technician_owner=True,
        )

        # Resolve target customer coordinates
        target_lat = cleaned['target_lat']
        target_lon = cleaned['target_lon']
        if target_lat is None or target_lon is None:
            if booking is not None and booking.customer_lat is not None and booking.customer_lon is not None:
                target_lat = float(booking.customer_lat)
                target_lon = float(booking.customer_lon)
            elif cleaned['zone_id'] is not None:
                z = FieldTelemetryService._get_zone_or_404(cleaned['zone_id'])
                target_lat = float(z.center_lat)
                target_lon = float(z.center_lon)
            else:
                raise FieldTelemetryValidationError(
                    "target_lat and target_lon are required when booking has no stored coordinates."
                )

        # Enforce check-in stage transitions based on latest ping for booking
        prior_pings = (
            TechnicianCheckinPing.query.filter_by(booking_id=booking_id)
            .order_by(TechnicianCheckinPing.recorded_at.desc(), TechnicianCheckinPing.id.desc())
            .all()
        )
        prev_ping = prior_pings[0] if prior_pings else None
        prev_stage = prev_ping.checkin_stage if prev_ping else None
        validated_stage = validate_stage_transition(prev_stage, cleaned['checkin_stage'])

        # Geo-fence containment check
        matched_zone: Optional[TelemetryGeofenceZone] = None
        containment_info: Optional[Dict[str, Any]] = None
        geofence_entered = False
        dist_from_zone_center_m: Optional[float] = None

        if cleaned['zone_id'] is not None:
            explicit_zone = FieldTelemetryService._get_zone_or_404(cleaned['zone_id'])
            containment_info = check_geofence_containment(
                cleaned['latitude'],
                cleaned['longitude'],
                explicit_zone.center_lat,
                explicit_zone.center_lon,
                explicit_zone.radius_meters,
            )
            matched_zone = explicit_zone
            geofence_entered = bool(containment_info['inside'] and explicit_zone.active)
            dist_from_zone_center_m = containment_info['distance_meters']
        else:
            active_zones = TelemetryGeofenceZone.query.filter_by(active=True).all()
            match = find_matching_geofence(cleaned['latitude'], cleaned['longitude'], active_zones)
            if match is not None:
                matched_zone = match['zone']
                containment_info = match['containment']
                geofence_entered = True
                dist_from_zone_center_m = containment_info['distance_meters']

        geofence_auto_promoted = False
        effective_stage = validated_stage
        if (
            geofence_entered
            and validated_stage == 'EN_ROUTE'
            and prev_stage in (None, 'DISPATCHED', 'EN_ROUTE')
        ):
            effective_stage = 'GEOFENCE_ENTERED'
            geofence_auto_promoted = True

        # Distance, bearing, and route deviation detection
        dist_km = calculate_haversine_km(
            cleaned['latitude'],
            cleaned['longitude'],
            target_lat,
            target_lon,
        )
        bearing_deg = calculate_bearing_degrees(
            cleaned['latitude'],
            cleaned['longitude'],
            target_lat,
            target_lon,
        )
        compass_dir = bearing_to_compass(bearing_deg)
        deviation = detect_route_deviation(
            current_lat=cleaned['latitude'],
            current_lon=cleaned['longitude'],
            target_lat=target_lat,
            target_lon=target_lon,
            previous_ping=prev_ping,
            speed_kmh=cleaned['speed_kmh'],
            checkin_stage=effective_stage,
            now=ts,
        )

        ping = TechnicianCheckinPing(
            ping_ref=_new_ref('PNG'),
            booking_id=booking_id,
            technician_id=technician_user.id,
            zone_id=matched_zone.id if matched_zone else None,
            checkin_stage=effective_stage,
            latitude=cleaned['latitude'],
            longitude=cleaned['longitude'],
            target_lat=round(float(target_lat), 6),
            target_lon=round(float(target_lon), 6),
            distance_to_target_km=round(dist_km, 3),
            bearing_degrees=bearing_deg,
            speed_kmh=cleaned['speed_kmh'],
            geofence_entered=geofence_entered,
            distance_from_zone_center_m=dist_from_zone_center_m,
            route_deviation_detected=deviation['deviation_detected'],
            deviation_reason=deviation['deviation_reason'],
            accuracy_meters=cleaned['accuracy_meters'],
            notes=cleaned['notes'],
            recorded_at=ts,
        )
        db.session.add(ping)
        db.session.flush()

        # Compute & log ETA drift forecast
        traffic_band = cleaned['traffic_band'] or (
            matched_zone.default_traffic_band if matched_zone else infer_traffic_band(ts)
        )
        zone_mult = matched_zone.congestion_multiplier if matched_zone else 1.0
        sla_target = matched_zone.sla_arrival_minutes if matched_zone else 35
        first_ping = prior_pings[-1] if prior_pings else None
        elapsed_min = (
            max(0.0, (ts - first_ping.recorded_at).total_seconds() / 60.0)
            if first_ping and first_ping.recorded_at
            else 0.0
        )

        eta_eval = forecast_eta_drift(
            remaining_distance_km=dist_km,
            traffic_band=traffic_band,
            zone_congestion_multiplier=zone_mult,
        )
        risk_eval = score_sla_breach_risk(
            projected_eta_minutes=eta_eval['projected_eta_minutes'],
            eta_drift_minutes=eta_eval['eta_drift_minutes'],
            sla_target_minutes=sla_target,
            elapsed_minutes=elapsed_min,
            route_anomaly_flag=deviation['deviation_detected'],
        )

        forecast = EtaDriftForecast(
            forecast_ref=_new_ref('ETA'),
            booking_id=booking_id,
            technician_id=technician_user.id,
            zone_id=matched_zone.id if matched_zone else None,
            ping_id=ping.id,
            traffic_band=eta_eval['traffic_band'],
            remaining_distance_km=eta_eval['remaining_distance_km'],
            baseline_eta_minutes=eta_eval['baseline_eta_minutes'],
            projected_eta_minutes=eta_eval['projected_eta_minutes'],
            eta_drift_minutes=eta_eval['eta_drift_minutes'],
            drift_pct=eta_eval['drift_pct'],
            sla_target_minutes=sla_target,
            sla_risk_score=risk_eval['sla_risk_score'],
            sla_risk_level=risk_eval['sla_risk_level'],
            breach_predicted=risk_eval['breach_predicted'],
            route_anomaly_flag=deviation['deviation_detected'],
            computed_at=ts,
        )
        db.session.add(forecast)
        db.session.commit()

        return {
            'ping': ping.to_dict(),
            'eta_forecast': forecast.to_dict(),
            'bearing_compass': compass_dir,
            'geofence': {
                'matched_zone': matched_zone.to_dict() if matched_zone else None,
                'entered': geofence_entered,
                'auto_promoted_stage': geofence_auto_promoted,
                'containment': containment_info,
            },
            'route_deviation': deviation,
        }

    # ------------------------------------------------------------------
    # Live Booking Telemetry & ETA Recompute
    # ------------------------------------------------------------------

    @staticmethod
    def get_booking_live_telemetry(booking_id: str, actor_user: Any = None) -> Dict[str, Any]:
        cleaned_bid = validate_booking_id(booking_id)
        booking = FieldTelemetryService._assert_booking_access(cleaned_bid, actor_user)

        pings = (
            TechnicianCheckinPing.query.filter_by(booking_id=cleaned_bid)
            .order_by(TechnicianCheckinPing.recorded_at.desc(), TechnicianCheckinPing.id.desc())
            .all()
        )
        forecasts = (
            EtaDriftForecast.query.filter_by(booking_id=cleaned_bid)
            .order_by(EtaDriftForecast.computed_at.desc(), EtaDriftForecast.id.desc())
            .all()
        )
        checklists = (
            OnSiteSafetyChecklist.query.filter_by(booking_id=cleaned_bid)
            .order_by(OnSiteSafetyChecklist.submitted_at.desc(), OnSiteSafetyChecklist.id.desc())
            .all()
        )

        latest_ping = pings[0] if pings else None
        latest_forecast = forecasts[0] if forecasts else None
        latest_checklist = checklists[0] if checklists else None
        safety_cleared = bool(
            latest_checklist
            and latest_checklist.passed
            and latest_checklist.status in ('PASSED', 'AUDITED_APPROVED')
        )

        return {
            'booking_id': cleaned_bid,
            'booking_status': booking.status if booking else None,
            'current_stage': latest_ping.checkin_stage if latest_ping else None,
            'geofence_entered_ever': any(bool(p.geofence_entered) for p in pings),
            'route_anomaly_count': sum(1 for p in pings if p.route_deviation_detected),
            'ping_count': len(pings),
            'safety_cleared': safety_cleared,
            'latest_ping': latest_ping.to_dict() if latest_ping else None,
            'latest_eta_forecast': latest_forecast.to_dict() if latest_forecast else None,
            'latest_safety_checklist': latest_checklist.to_dict() if latest_checklist else None,
            'pings': [p.to_dict() for p in pings[:20]],
            'eta_forecasts': [f.to_dict() for f in forecasts[:10]],
            'safety_checklists': [c.to_dict() for c in checklists],
        }

    @staticmethod
    def recompute_booking_eta(
        booking_id: str,
        data: Dict[str, Any],
        actor_user: Any,
        now: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        cleaned_bid = validate_booking_id(booking_id)
        FieldTelemetryService._assert_booking_access(cleaned_bid, actor_user)
        ts = now or _utcnow()

        pings = (
            TechnicianCheckinPing.query.filter_by(booking_id=cleaned_bid)
            .order_by(TechnicianCheckinPing.recorded_at.desc(), TechnicianCheckinPing.id.desc())
            .all()
        )
        if not pings:
            raise FieldTelemetryNotFoundError(
                f"No check-in pings recorded yet for booking '{cleaned_bid}'."
            )
        latest_ping = pings[0]
        first_ping = pings[-1]

        traffic_band = str(data.get('traffic_band') or '').strip().upper()
        if not traffic_band:
            traffic_band = infer_traffic_band(ts)
        if traffic_band not in TRAFFIC_BANDS:
            raise FieldTelemetryValidationError(f"traffic_band must be one of {TRAFFIC_BANDS}.")

        lat = latest_ping.latitude
        lon = latest_ping.longitude
        if 'latitude' in data or 'longitude' in data:
            if 'latitude' not in data or 'longitude' not in data:
                raise FieldTelemetryValidationError("Both latitude and longitude must be provided together.")
            lat, lon = validate_coordinates(
                data.get('latitude'),
                data.get('longitude'),
                city=str(data.get('city') or 'Vijayawada'),
                strict_vijayawada=bool(data.get('strict_vijayawada', False)),
            )

        zone = db.session.get(TelemetryGeofenceZone, latest_ping.zone_id) if latest_ping.zone_id else None
        zone_mult = zone.congestion_multiplier if zone else 1.0
        sla_target = zone.sla_arrival_minutes if zone else 35
        if data.get('sla_target_minutes') is not None:
            try:
                sla_target = int(data['sla_target_minutes'])
            except (TypeError, ValueError) as exc:
                raise FieldTelemetryValidationError("sla_target_minutes must be an integer.") from exc
            if sla_target < 10 or sla_target > 240:
                raise FieldTelemetryValidationError("sla_target_minutes must be between 10 and 240.")

        dist_km = calculate_haversine_km(lat, lon, latest_ping.target_lat, latest_ping.target_lon)
        elapsed_min = max(0.0, (ts - first_ping.recorded_at).total_seconds() / 60.0) if first_ping.recorded_at else 0.0

        eta_eval = forecast_eta_drift(
            remaining_distance_km=dist_km,
            traffic_band=traffic_band,
            zone_congestion_multiplier=zone_mult,
        )
        risk_eval = score_sla_breach_risk(
            projected_eta_minutes=eta_eval['projected_eta_minutes'],
            eta_drift_minutes=eta_eval['eta_drift_minutes'],
            sla_target_minutes=sla_target,
            elapsed_minutes=elapsed_min,
            route_anomaly_flag=bool(latest_ping.route_deviation_detected),
        )

        forecast = EtaDriftForecast(
            forecast_ref=_new_ref('ETA'),
            booking_id=cleaned_bid,
            technician_id=latest_ping.technician_id,
            zone_id=latest_ping.zone_id,
            ping_id=latest_ping.id,
            traffic_band=eta_eval['traffic_band'],
            remaining_distance_km=eta_eval['remaining_distance_km'],
            baseline_eta_minutes=eta_eval['baseline_eta_minutes'],
            projected_eta_minutes=eta_eval['projected_eta_minutes'],
            eta_drift_minutes=eta_eval['eta_drift_minutes'],
            drift_pct=eta_eval['drift_pct'],
            sla_target_minutes=sla_target,
            sla_risk_score=risk_eval['sla_risk_score'],
            sla_risk_level=risk_eval['sla_risk_level'],
            breach_predicted=risk_eval['breach_predicted'],
            route_anomaly_flag=bool(latest_ping.route_deviation_detected),
            computed_at=ts,
        )
        db.session.add(forecast)
        db.session.commit()
        return forecast.to_dict()

    @staticmethod
    def get_booking_eta_history(booking_id: str, actor_user: Any = None) -> List[Dict[str, Any]]:
        cleaned_bid = validate_booking_id(booking_id)
        FieldTelemetryService._assert_booking_access(cleaned_bid, actor_user)
        rows = (
            EtaDriftForecast.query.filter_by(booking_id=cleaned_bid)
            .order_by(EtaDriftForecast.computed_at.desc(), EtaDriftForecast.id.desc())
            .all()
        )
        return [r.to_dict() for r in rows]

    # ------------------------------------------------------------------
    # Mandatory Pre-Repair Safety Checklists & Supervisor Audit
    # ------------------------------------------------------------------

    @staticmethod
    def submit_safety_checklist(data: Dict[str, Any], technician_user: Any) -> Dict[str, Any]:
        cleaned = validate_safety_checklist_payload(data)
        booking_id = cleaned['booking_id']
        FieldTelemetryService._assert_booking_access(
            booking_id,
            technician_user,
            require_technician_owner=True,
        )

        zone_id = cleaned['zone_id']
        if zone_id is not None:
            FieldTelemetryService._get_zone_or_404(zone_id)
        else:
            latest_ping = (
                TechnicianCheckinPing.query.filter_by(booking_id=booking_id)
                .order_by(TechnicianCheckinPing.recorded_at.desc(), TechnicianCheckinPing.id.desc())
                .first()
            )
            if latest_ping:
                zone_id = latest_ping.zone_id

        eval_res = cleaned['evaluation']
        passed = bool(eval_res['passed'])
        status = 'PASSED' if passed else 'FAILED'
        failure_reasons_str = '; '.join(eval_res['failure_reasons']) if eval_res['failure_reasons'] else None

        checklist = OnSiteSafetyChecklist(
            checklist_ref=_new_ref('SAF'),
            booking_id=booking_id,
            technician_id=technician_user.id,
            zone_id=zone_id,
            appliance_category=cleaned['appliance_category'],
            line_voltage_v=cleaned['line_voltage_v'],
            neutral_earth_voltage_v=cleaned['neutral_earth_voltage_v'],
            earthing_status=cleaned['earthing_status'],
            mcb_isolated=cleaned['mcb_isolated'],
            ppe_insulated_gloves=cleaned['ppe_insulated_gloves'],
            ppe_dielectric_boots=cleaned['ppe_dielectric_boots'],
            leakage_current_ma=cleaned['leakage_current_ma'],
            refrigerant_leak_check_ok=cleaned['refrigerant_leak_check_ok'],
            safety_score_pct=eval_res['safety_score_pct'],
            passed=passed,
            failure_reasons=failure_reasons_str,
            status=status,
            technician_notes=cleaned['technician_notes'],
        )
        db.session.add(checklist)
        db.session.commit()

        payload = checklist.to_dict()
        payload['repair_cleared'] = passed
        return payload

    @staticmethod
    def list_safety_checklists(
        actor_user: Any,
        booking_id: Optional[str] = None,
        status: Optional[str] = None,
        passed: Optional[str] = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        query = OnSiteSafetyChecklist.query
        if actor_user and actor_user.role == 'TECHNICIAN':
            query = query.filter_by(technician_id=actor_user.id)
        elif actor_user and actor_user.role == 'CUSTOMER':
            if not booking_id:
                raise FieldTelemetryError(
                    "Customers must filter by their booking_id to inspect safety checklists.",
                    status_code=403,
                )
            FieldTelemetryService._assert_booking_access(validate_booking_id(booking_id), actor_user)

        if booking_id:
            query = query.filter_by(booking_id=validate_booking_id(booking_id))
        if status:
            st = str(status).strip().upper()
            if st not in CHECKLIST_STATUSES:
                raise FieldTelemetryValidationError(f"Invalid status '{status}'.")
            query = query.filter_by(status=st)
        if passed is not None and str(passed).strip() != '':
            norm = str(passed).strip().lower()
            if norm in ('true', '1', 'yes'):
                query = query.filter_by(passed=True)
            elif norm in ('false', '0', 'no'):
                query = query.filter_by(passed=False)
            else:
                raise FieldTelemetryValidationError("passed filter must be true or false.")

        rows = (
            query.order_by(OnSiteSafetyChecklist.submitted_at.desc(), OnSiteSafetyChecklist.id.desc())
            .limit(max(1, min(int(limit), 500)))
            .all()
        )
        return [r.to_dict() for r in rows]

    @staticmethod
    def get_safety_checklist(checklist_id: int, actor_user: Any = None) -> Dict[str, Any]:
        checklist = FieldTelemetryService._get_checklist_or_404(checklist_id)
        if actor_user and actor_user.role == 'TECHNICIAN' and checklist.technician_id != actor_user.id:
            raise FieldTelemetryError("Cannot access another technician's safety checklist.", status_code=403)
        if actor_user and actor_user.role == 'CUSTOMER':
            FieldTelemetryService._assert_booking_access(checklist.booking_id, actor_user)
        return checklist.to_dict()

    @staticmethod
    def audit_safety_checklist(
        checklist_id: int,
        data: Dict[str, Any],
        auditor_user_id: int,
    ) -> Dict[str, Any]:
        checklist = FieldTelemetryService._get_checklist_or_404(checklist_id)
        cleaned = validate_safety_audit_payload(data)

        if cleaned['decision'] == 'APPROVED' and not checklist.passed:
            raise FieldTelemetryConflictError(
                "Cannot approve a failed safety checklist; technician must remediate hazards and resubmit."
            )

        checklist.status = (
            'AUDITED_APPROVED' if cleaned['decision'] == 'APPROVED' else 'AUDITED_REJECTED'
        )
        checklist.audited_by_user_id = auditor_user_id
        checklist.audit_notes = cleaned['audit_notes']
        checklist.audited_at = _utcnow()
        db.session.commit()
        return checklist.to_dict()

    # ------------------------------------------------------------------
    # Live Telemetry Ops Dashboard & Technician Console Snapshot
    # ------------------------------------------------------------------

    @staticmethod
    def get_ops_summary(city: Optional[str] = None) -> Dict[str, Any]:
        zone_query = TelemetryGeofenceZone.query
        if city and str(city).strip():
            zone_query = zone_query.filter(
                db.func.lower(TelemetryGeofenceZone.city) == str(city).strip().lower()
            )
        zones = zone_query.all()
        zone_ids = {z.id for z in zones}

        pings_query = TechnicianCheckinPing.query
        forecasts_query = EtaDriftForecast.query
        checklists_query = OnSiteSafetyChecklist.query

        if city and str(city).strip():
            if zone_ids:
                pings_query = pings_query.filter(TechnicianCheckinPing.zone_id.in_(zone_ids))
                forecasts_query = forecasts_query.filter(EtaDriftForecast.zone_id.in_(zone_ids))
                checklists_query = checklists_query.filter(OnSiteSafetyChecklist.zone_id.in_(zone_ids))
            else:
                pings_query = pings_query.filter(db.literal(False))
                forecasts_query = forecasts_query.filter(db.literal(False))
                checklists_query = checklists_query.filter(db.literal(False))

        pings = pings_query.order_by(TechnicianCheckinPing.recorded_at.desc(), TechnicianCheckinPing.id.desc()).all()
        forecasts = forecasts_query.order_by(EtaDriftForecast.computed_at.desc(), EtaDriftForecast.id.desc()).all()
        checklists = checklists_query.all()

        latest_ping_by_booking: Dict[str, TechnicianCheckinPing] = {}
        geofence_bookings: set[str] = set()
        anomaly_count = 0
        for p in pings:
            if p.booking_id not in latest_ping_by_booking:
                latest_ping_by_booking[p.booking_id] = p
            if p.geofence_entered:
                geofence_bookings.add(p.booking_id)
            if p.route_deviation_detected:
                anomaly_count += 1

        latest_forecast_by_booking: Dict[str, EtaDriftForecast] = {}
        for f in forecasts:
            if f.booking_id not in latest_forecast_by_booking:
                latest_forecast_by_booking[f.booking_id] = f

        tracked_count = len(latest_ping_by_booking)
        geofence_compliance_pct = (
            round((len(geofence_bookings) / tracked_count) * 100.0, 2) if tracked_count > 0 else 100.0
        )

        latest_forecasts = list(latest_forecast_by_booking.values())
        avg_drift = (
            round(sum(f.eta_drift_minutes for f in latest_forecasts) / len(latest_forecasts), 2)
            if latest_forecasts
            else 0.0
        )
        high_risk_count = sum(
            1 for f in latest_forecasts if f.sla_risk_level in ('HIGH', 'CRITICAL')
        )
        breach_predicted_count = sum(1 for f in latest_forecasts if f.breach_predicted)

        checklists_total = len(checklists)
        checklists_passed = sum(1 for c in checklists if c.passed)
        safety_pass_rate = (
            round((checklists_passed / checklists_total) * 100.0, 2) if checklists_total > 0 else 100.0
        )

        # Zone-level breakdown
        zone_breakdown: List[Dict[str, Any]] = []
        for z in zones:
            z_pings = [p for p in pings if p.zone_id == z.id]
            z_forecasts = [f for f in latest_forecasts if f.zone_id == z.id]
            z_checks = [c for c in checklists if c.zone_id == z.id]
            z_avg_drift = (
                round(sum(f.eta_drift_minutes for f in z_forecasts) / len(z_forecasts), 2)
                if z_forecasts
                else 0.0
            )
            z_avg_risk = (
                round(sum(f.sla_risk_score for f in z_forecasts) / len(z_forecasts), 2)
                if z_forecasts
                else 0.0
            )
            zone_breakdown.append({
                'zone_id': z.id,
                'zone_code': z.zone_code,
                'zone_name': z.zone_name,
                'city': z.city,
                'active': bool(z.active),
                'ping_count': len(z_pings),
                'geofence_entries': sum(1 for p in z_pings if p.geofence_entered),
                'avg_eta_drift_minutes': z_avg_drift,
                'avg_sla_risk_score': z_avg_risk,
                'safety_checklists': len(z_checks),
            })

        active_feed: List[Dict[str, Any]] = []
        for bid, lp in list(latest_ping_by_booking.items())[:25]:
            lf = latest_forecast_by_booking.get(bid)
            active_feed.append({
                'booking_id': bid,
                'technician_id': lp.technician_id,
                'checkin_stage': lp.checkin_stage,
                'geofence_entered': bool(lp.geofence_entered),
                'route_deviation_detected': bool(lp.route_deviation_detected),
                'distance_to_target_km': round(float(lp.distance_to_target_km), 3),
                'recorded_at': lp.recorded_at.isoformat() if lp.recorded_at else None,
                'eta_forecast': lf.to_dict() if lf else None,
            })

        return {
            'kpis': {
                'zones_total': len(zones),
                'zones_active': sum(1 for z in zones if z.active),
                'tracked_bookings': tracked_count,
                'total_pings': len(pings),
                'geofence_compliant_bookings': len(geofence_bookings),
                'geofence_compliance_pct': geofence_compliance_pct,
                'route_anomalies_count': anomaly_count,
                'average_eta_drift_minutes': avg_drift,
                'high_or_critical_risk_bookings': high_risk_count,
                'breach_predicted_bookings': breach_predicted_count,
                'safety_checklists_total': checklists_total,
                'safety_checklists_passed': checklists_passed,
                'safety_pass_rate_pct': safety_pass_rate,
            },
            'zone_breakdown': zone_breakdown,
            'active_telemetry_feed': active_feed,
        }

    @staticmethod
    def get_technician_telemetry_snapshot(technician_user_id: int) -> Dict[str, Any]:
        tech_profile = Technician.query.filter_by(user_id=technician_user_id).first()
        active_bookings: List[Dict[str, Any]] = []
        if tech_profile is not None:
            bookings = (
                Booking.query.filter(
                    Booking.technician_id == tech_profile.id,
                    ~Booking.status.in_(['COMPLETED', 'CANCELLED']),
                )
                .order_by(Booking.updated_at.desc())
                .limit(20)
                .all()
            )
            active_bookings = [b.to_dict() for b in bookings]

        recent_pings = (
            TechnicianCheckinPing.query.filter_by(technician_id=technician_user_id)
            .order_by(TechnicianCheckinPing.recorded_at.desc(), TechnicianCheckinPing.id.desc())
            .limit(25)
            .all()
        )
        recent_forecasts = (
            EtaDriftForecast.query.filter_by(technician_id=technician_user_id)
            .order_by(EtaDriftForecast.computed_at.desc(), EtaDriftForecast.id.desc())
            .limit(15)
            .all()
        )
        recent_checklists = (
            OnSiteSafetyChecklist.query.filter_by(technician_id=technician_user_id)
            .order_by(OnSiteSafetyChecklist.submitted_at.desc(), OnSiteSafetyChecklist.id.desc())
            .limit(20)
            .all()
        )
        active_zones = (
            TelemetryGeofenceZone.query.filter_by(active=True)
            .order_by(TelemetryGeofenceZone.zone_code.asc())
            .all()
        )

        return {
            'technician_user_id': technician_user_id,
            'technician_profile_id': tech_profile.id if tech_profile else None,
            'active_bookings': active_bookings,
            'recent_pings': [p.to_dict() for p in recent_pings],
            'recent_forecasts': [f.to_dict() for f in recent_forecasts],
            'recent_safety_checklists': [c.to_dict() for c in recent_checklists],
            'active_zones': [z.to_dict() for z in active_zones],
        }
