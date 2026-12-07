"""
FIXCONNECT - Field Telemetry, Geo-Fence Check-In & Safety Checklists ORM Models
Tables are strictly prefixed with `ft_`.
"""

from datetime import datetime, timezone

from backend.extensions import db


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


TRAFFIC_BANDS = (
    'OFF_PEAK',
    'MIDDAY',
    'PEAK_MORNING',
    'PEAK_EVENING',
    'SEVERE_CONGESTION',
)

CHECKIN_STAGES = (
    'DISPATCHED',
    'EN_ROUTE',
    'GEOFENCE_ENTERED',
    'ON_SITE_ARRIVED',
    'WORK_STARTED',
    'COMPLETED',
)

RISK_LEVELS = ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')

EARTHING_STATUSES = ('PROPER', 'WEAK', 'OPEN_GROUND', 'REVERSED_POLARITY')

CHECKLIST_STATUSES = (
    'PASSED',
    'FAILED',
    'PENDING_AUDIT',
    'AUDITED_APPROVED',
    'AUDITED_REJECTED',
)


class TelemetryGeofenceZone(db.Model):
    """Operational circular geo-fence zone with SLA arrival target and traffic band baseline."""

    __tablename__ = 'ft_geofence_zones'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    zone_code = db.Column(db.String(64), unique=True, nullable=False, index=True)
    zone_name = db.Column(db.String(140), nullable=False)
    city = db.Column(db.String(80), nullable=False, default='Vijayawada', index=True)
    ward_code = db.Column(db.String(32), nullable=True, index=True)
    center_lat = db.Column(db.Float, nullable=False)
    center_lon = db.Column(db.Float, nullable=False)
    radius_meters = db.Column(db.Integer, nullable=False, default=500)
    sla_arrival_minutes = db.Column(db.Integer, nullable=False, default=35)
    default_traffic_band = db.Column(
        db.Enum(*TRAFFIC_BANDS, name='ft_zone_traffic_bands'),
        nullable=False,
        default='MIDDAY',
    )
    congestion_multiplier = db.Column(db.Float, nullable=False, default=1.15)
    active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    created_by_user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='SET NULL'),
        nullable=True,
        index=True,
    )
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)

    pings = db.relationship('TechnicianCheckinPing', backref='zone', lazy=True)
    forecasts = db.relationship('EtaDriftForecast', backref='zone', lazy=True)
    checklists = db.relationship('OnSiteSafetyChecklist', backref='zone', lazy=True)

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'zone_code': self.zone_code,
            'zone_name': self.zone_name,
            'city': self.city,
            'ward_code': self.ward_code,
            'center_lat': round(float(self.center_lat), 6),
            'center_lon': round(float(self.center_lon), 6),
            'radius_meters': int(self.radius_meters),
            'sla_arrival_minutes': int(self.sla_arrival_minutes),
            'default_traffic_band': self.default_traffic_band,
            'congestion_multiplier': round(float(self.congestion_multiplier), 3),
            'active': bool(self.active),
            'created_by_user_id': self.created_by_user_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class TechnicianCheckinPing(db.Model):
    """GPS telemetry breadcrumb and stage check-in recorded by a field technician."""

    __tablename__ = 'ft_checkin_pings'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    ping_ref = db.Column(db.String(64), unique=True, nullable=False, index=True)
    booking_id = db.Column(db.String(32), nullable=False, index=True)
    technician_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    zone_id = db.Column(
        db.Integer,
        db.ForeignKey('ft_geofence_zones.id', ondelete='SET NULL'),
        nullable=True,
        index=True,
    )
    checkin_stage = db.Column(
        db.Enum(*CHECKIN_STAGES, name='ft_checkin_stages'),
        nullable=False,
        index=True,
    )
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    target_lat = db.Column(db.Float, nullable=False)
    target_lon = db.Column(db.Float, nullable=False)
    distance_to_target_km = db.Column(db.Float, nullable=False)
    bearing_degrees = db.Column(db.Float, nullable=False)
    speed_kmh = db.Column(db.Float, nullable=False, default=0.0)
    geofence_entered = db.Column(db.Boolean, nullable=False, default=False, index=True)
    distance_from_zone_center_m = db.Column(db.Float, nullable=True)
    route_deviation_detected = db.Column(db.Boolean, nullable=False, default=False, index=True)
    deviation_reason = db.Column(db.String(200), nullable=True)
    accuracy_meters = db.Column(db.Float, nullable=False, default=15.0)
    notes = db.Column(db.Text, nullable=True)
    recorded_at = db.Column(db.DateTime, default=_utcnow, nullable=False, index=True)

    forecasts = db.relationship('EtaDriftForecast', backref='ping', lazy=True)

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'ping_ref': self.ping_ref,
            'booking_id': self.booking_id,
            'technician_id': self.technician_id,
            'zone_id': self.zone_id,
            'zone_code': self.zone.zone_code if self.zone else None,
            'zone_name': self.zone.zone_name if self.zone else None,
            'checkin_stage': self.checkin_stage,
            'latitude': round(float(self.latitude), 6),
            'longitude': round(float(self.longitude), 6),
            'target_lat': round(float(self.target_lat), 6),
            'target_lon': round(float(self.target_lon), 6),
            'distance_to_target_km': round(float(self.distance_to_target_km), 3),
            'bearing_degrees': round(float(self.bearing_degrees), 2),
            'speed_kmh': round(float(self.speed_kmh or 0.0), 2),
            'geofence_entered': bool(self.geofence_entered),
            'distance_from_zone_center_m': (
                round(float(self.distance_from_zone_center_m), 2)
                if self.distance_from_zone_center_m is not None
                else None
            ),
            'route_deviation_detected': bool(self.route_deviation_detected),
            'deviation_reason': self.deviation_reason,
            'accuracy_meters': round(float(self.accuracy_meters or 0.0), 2),
            'notes': self.notes,
            'recorded_at': self.recorded_at.isoformat() if self.recorded_at else None,
        }


class EtaDriftForecast(db.Model):
    """Traffic-band ETA drift forecast and SLA breach risk score snapshot for a booking."""

    __tablename__ = 'ft_eta_forecasts'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    forecast_ref = db.Column(db.String(64), unique=True, nullable=False, index=True)
    booking_id = db.Column(db.String(32), nullable=False, index=True)
    technician_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    zone_id = db.Column(
        db.Integer,
        db.ForeignKey('ft_geofence_zones.id', ondelete='SET NULL'),
        nullable=True,
        index=True,
    )
    ping_id = db.Column(
        db.Integer,
        db.ForeignKey('ft_checkin_pings.id', ondelete='SET NULL'),
        nullable=True,
        index=True,
    )
    traffic_band = db.Column(
        db.Enum(*TRAFFIC_BANDS, name='ft_forecast_traffic_bands'),
        nullable=False,
        index=True,
    )
    remaining_distance_km = db.Column(db.Float, nullable=False)
    baseline_eta_minutes = db.Column(db.Integer, nullable=False)
    projected_eta_minutes = db.Column(db.Integer, nullable=False)
    eta_drift_minutes = db.Column(db.Integer, nullable=False)
    drift_pct = db.Column(db.Float, nullable=False)
    sla_target_minutes = db.Column(db.Integer, nullable=False, default=35)
    sla_risk_score = db.Column(db.Float, nullable=False)
    sla_risk_level = db.Column(
        db.Enum(*RISK_LEVELS, name='ft_sla_risk_levels'),
        nullable=False,
        index=True,
    )
    breach_predicted = db.Column(db.Boolean, nullable=False, default=False, index=True)
    route_anomaly_flag = db.Column(db.Boolean, nullable=False, default=False)
    computed_at = db.Column(db.DateTime, default=_utcnow, nullable=False, index=True)

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'forecast_ref': self.forecast_ref,
            'booking_id': self.booking_id,
            'technician_id': self.technician_id,
            'zone_id': self.zone_id,
            'zone_code': self.zone.zone_code if self.zone else None,
            'ping_id': self.ping_id,
            'traffic_band': self.traffic_band,
            'remaining_distance_km': round(float(self.remaining_distance_km), 3),
            'baseline_eta_minutes': int(self.baseline_eta_minutes),
            'projected_eta_minutes': int(self.projected_eta_minutes),
            'eta_drift_minutes': int(self.eta_drift_minutes),
            'drift_pct': round(float(self.drift_pct), 2),
            'sla_target_minutes': int(self.sla_target_minutes),
            'sla_risk_score': round(float(self.sla_risk_score), 2),
            'sla_risk_level': self.sla_risk_level,
            'breach_predicted': bool(self.breach_predicted),
            'route_anomaly_flag': bool(self.route_anomaly_flag),
            'computed_at': self.computed_at.isoformat() if self.computed_at else None,
        }


class OnSiteSafetyChecklist(db.Model):
    """Mandatory pre-repair electrical, earthing, PPE, and containment safety checklist."""

    __tablename__ = 'ft_safety_checklists'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    checklist_ref = db.Column(db.String(64), unique=True, nullable=False, index=True)
    booking_id = db.Column(db.String(32), nullable=False, index=True)
    technician_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    zone_id = db.Column(
        db.Integer,
        db.ForeignKey('ft_geofence_zones.id', ondelete='SET NULL'),
        nullable=True,
        index=True,
    )
    appliance_category = db.Column(db.String(64), nullable=False, default='GENERAL')
    line_voltage_v = db.Column(db.Float, nullable=False)
    neutral_earth_voltage_v = db.Column(db.Float, nullable=False)
    earthing_status = db.Column(
        db.Enum(*EARTHING_STATUSES, name='ft_earthing_statuses'),
        nullable=False,
        index=True,
    )
    mcb_isolated = db.Column(db.Boolean, nullable=False)
    ppe_insulated_gloves = db.Column(db.Boolean, nullable=False)
    ppe_dielectric_boots = db.Column(db.Boolean, nullable=False)
    leakage_current_ma = db.Column(db.Float, nullable=False, default=0.0)
    refrigerant_leak_check_ok = db.Column(db.Boolean, nullable=False, default=True)
    safety_score_pct = db.Column(db.Float, nullable=False)
    passed = db.Column(db.Boolean, nullable=False, index=True)
    failure_reasons = db.Column(db.Text, nullable=True)
    status = db.Column(
        db.Enum(*CHECKLIST_STATUSES, name='ft_checklist_statuses'),
        nullable=False,
        index=True,
    )
    technician_notes = db.Column(db.Text, nullable=True)
    audited_by_user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='SET NULL'),
        nullable=True,
        index=True,
    )
    audit_notes = db.Column(db.Text, nullable=True)
    audited_at = db.Column(db.DateTime, nullable=True)
    submitted_at = db.Column(db.DateTime, default=_utcnow, nullable=False, index=True)

    def to_dict(self) -> dict:
        reasons = [r for r in (self.failure_reasons or '').split(';') if r.strip()]
        return {
            'id': self.id,
            'checklist_ref': self.checklist_ref,
            'booking_id': self.booking_id,
            'technician_id': self.technician_id,
            'zone_id': self.zone_id,
            'zone_code': self.zone.zone_code if self.zone else None,
            'appliance_category': self.appliance_category,
            'line_voltage_v': round(float(self.line_voltage_v), 2),
            'neutral_earth_voltage_v': round(float(self.neutral_earth_voltage_v), 2),
            'earthing_status': self.earthing_status,
            'mcb_isolated': bool(self.mcb_isolated),
            'ppe_insulated_gloves': bool(self.ppe_insulated_gloves),
            'ppe_dielectric_boots': bool(self.ppe_dielectric_boots),
            'leakage_current_ma': round(float(self.leakage_current_ma or 0.0), 2),
            'refrigerant_leak_check_ok': bool(self.refrigerant_leak_check_ok),
            'safety_score_pct': round(float(self.safety_score_pct), 2),
            'passed': bool(self.passed),
            'failure_reasons': reasons,
            'status': self.status,
            'technician_notes': self.technician_notes,
            'audited_by_user_id': self.audited_by_user_id,
            'audit_notes': self.audit_notes,
            'audited_at': self.audited_at.isoformat() if self.audited_at else None,
            'submitted_at': self.submitted_at.isoformat() if self.submitted_at else None,
        }
