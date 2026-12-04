"""
FixConnect - Advanced Diagnostics & Telemetry REST Blueprint
============================================================
Exposes REST endpoints for power electronics diagnostics, HVAC thermodynamic cycles,
firmware packet decoding, fleet routing optimization, acoustic spectrogram classification,
and escrow ledger calculations.
"""

from flask import Blueprint, request, jsonify
from backend.middleware.auth_middleware import admin_required, roles_required
from backend.services.power_electronics_service import power_electronics_service
from backend.services.hvac_thermodynamic_engine import hvac_thermodynamic_engine
from backend.services.appliance_firmware_diagnostics import appliance_firmware_diagnostics
from backend.services.fleet_dispatch_optimizer import fleet_dispatch_optimizer
from backend.services.escrow_accounting_ledger import escrow_accounting_ledger
from ai_ml.acoustic_spectrogram_classifier import acoustic_dsp_classifier
from backend.utils.response import api_response, api_error

advanced_diagnostics_bp = Blueprint('advanced_diagnostics', __name__, url_prefix='/api/diagnostics')


# --------------------------------------------------------------------------
# Power Electronics Endpoints
# --------------------------------------------------------------------------

@advanced_diagnostics_bp.route('/power-electronics/dc-bus', methods=['POST'])
@roles_required('TECHNICIAN', 'ADMIN')
def diagnose_dc_bus():
    """Calculate DC bus voltage, ripple percentage, and capacitor health."""
    data = request.get_json() or {}
    try:
        ac_rms = float(data.get('ac_rms_voltage', 230.0))
        load_amps = float(data.get('load_current_amps', 5.0))
        cap_uf = float(data.get('filter_capacitance_uf', 680.0))
        freq = float(data.get('line_frequency_hz', 50.0))
    except (ValueError, TypeError):
        return api_error("Invalid numeric parameters", status_code=400)

    result = power_electronics_service.calculate_dc_bus_voltage(ac_rms, load_amps, cap_uf, freq)
    return api_response(result)


@advanced_diagnostics_bp.route('/power-electronics/inverter-thermal', methods=['POST'])
@roles_required('TECHNICIAN', 'ADMIN')
def evaluate_inverter_thermal():
    """Evaluate 3-phase inverter bridge losses and junction temperature."""
    data = request.get_json() or {}
    try:
        device_type = data.get('device_type', 'IGBT_600V_30A')
        freq_khz = float(data.get('switching_frequency_khz', 16.0))
        rms_curr = float(data.get('rms_phase_current', 8.5))
        duty = float(data.get('duty_cycle', 0.65))
        ambient = float(data.get('ambient_temp_c', 35.0))
        heatsink_r = float(data.get('heatsink_r_th', 1.2))
    except (ValueError, TypeError):
        return api_error("Invalid numeric parameters", status_code=400)

    result = power_electronics_service.evaluate_inverter_losses_and_thermals(
        device_type, freq_khz, rms_curr, duty, ambient, heatsink_r
    )
    return api_response(result)


@advanced_diagnostics_bp.route('/power-electronics/smps-pwm', methods=['POST'])
@roles_required('TECHNICIAN', 'ADMIN')
def diagnose_smps_pwm():
    """Diagnose SMPS feedback, Vcc rail, snubber, and optocoupler health."""
    data = request.get_json() or {}
    try:
        fb_pin = float(data.get('feedback_voltage_pin', 2.4))
        vcc = float(data.get('vcc_rail_voltage', 14.5))
        drain_v = float(data.get('drain_peak_voltage', 480.0))
        opto_v = float(data.get('opto_emitter_voltage', 1.2))
    except (ValueError, TypeError):
        return api_error("Invalid numeric parameters", status_code=400)

    result = power_electronics_service.diagnose_smps_pwm_telemetry(fb_pin, vcc, drain_v, opto_v)
    return api_response(result)


@advanced_diagnostics_bp.route('/power-electronics/bldc-winding', methods=['POST'])
@roles_required('TECHNICIAN', 'ADMIN')
def analyze_bldc_winding():
    """Analyze BLDC motor stator winding symmetry and Megger insulation resistance."""
    data = request.get_json() or {}
    try:
        ru = float(data.get('phase_u_resistance', 2.45))
        rv = float(data.get('phase_v_resistance', 2.46))
        rw = float(data.get('phase_w_resistance', 2.44))
        lu = float(data.get('phase_u_inductance_mh', 12.1))
        lv = float(data.get('phase_v_inductance_mh', 12.0))
        lw = float(data.get('phase_w_inductance_mh', 12.2))
        megger = float(data.get('megger_insulation_mohm', 50.0))
    except (ValueError, TypeError):
        return api_error("Invalid numeric parameters", status_code=400)

    result = power_electronics_service.analyze_bldc_winding_symmetry(ru, rv, rw, lu, lv, lw, megger)
    return api_response(result)


@advanced_diagnostics_bp.route('/power-electronics/fault/<code_id>', methods=['GET'])
@roles_required('TECHNICIAN', 'ADMIN')
def lookup_electronic_fault(code_id):
    """Lookup standardized root cause and test steps for electronic error code."""
    result = power_electronics_service.lookup_hardware_fault_code(code_id)
    return api_response(result)


# --------------------------------------------------------------------------
# HVAC & Refrigeration Endpoints
# --------------------------------------------------------------------------

@advanced_diagnostics_bp.route('/hvac/cycle-analysis', methods=['POST'])
@roles_required('TECHNICIAN', 'ADMIN')
def analyze_hvac_cycle():
    """Perform thermodynamic vapor-compression cycle analysis."""
    data = request.get_json() or {}
    try:
        ref = data.get('refrigerant', 'R32')
        suction_p = float(data.get('suction_pressure_psig', 118.0))
        suction_t = float(data.get('suction_line_temp_c', 12.0))
        head_p = float(data.get('head_pressure_psig', 365.0))
        liq_t = float(data.get('liquid_line_temp_c', 42.0))
        ambient = float(data.get('ambient_temp_c', 35.0))
        indoor_wb = float(data.get('indoor_wet_bulb_c', 19.5))
    except (ValueError, TypeError):
        return api_error("Invalid parameters for HVAC cycle analysis", status_code=400)

    result = hvac_thermodynamic_engine.compute_cycle_diagnostics(
        ref, suction_p, suction_t, head_p, liq_t, ambient, indoor_wb
    )
    return api_response(result)


@advanced_diagnostics_bp.route('/hvac/psychrometrics', methods=['POST'])
@roles_required('TECHNICIAN', 'ADMIN')
def compute_psychrometrics():
    """Calculate psychrometric enthalpy, dew point, wet-bulb, and humidity ratio."""
    data = request.get_json() or {}
    try:
        dry_bulb = float(data.get('dry_bulb_c', 28.0))
        rh = float(data.get('relative_humidity_percent', 60.0))
        p_atm = float(data.get('atmospheric_pressure_kpa', 101.325))
    except (ValueError, TypeError):
        return api_error("Invalid psychrometric inputs", status_code=400)

    result = hvac_thermodynamic_engine.calculate_psychrometric_properties(dry_bulb, rh, p_atm)
    return api_response(result)


@advanced_diagnostics_bp.route('/hvac/capacity', methods=['POST'])
@roles_required('TECHNICIAN', 'ADMIN')
def compute_cooling_capacity():
    """Calculate evaporator sensible, latent, and total heat removal capacity."""
    data = request.get_json() or {}
    try:
        cfm = float(data.get('airflow_cfm', 450.0))
        t_in = float(data.get('entering_dry_bulb_c', 27.0))
        rh_in = float(data.get('entering_rh_percent', 55.0))
        t_out = float(data.get('leaving_dry_bulb_c', 15.0))
        rh_out = float(data.get('leaving_rh_percent', 88.0))
    except (ValueError, TypeError):
        return api_error("Invalid capacity test parameters", status_code=400)

    result = hvac_thermodynamic_engine.calculate_sensible_and_latent_capacity(
        cfm, t_in, rh_in, t_out, rh_out
    )
    return api_response(result)


# --------------------------------------------------------------------------
# Firmware & Serial Telemetry Endpoints
# --------------------------------------------------------------------------

@advanced_diagnostics_bp.route('/firmware/decode-frame', methods=['POST'])
@roles_required('TECHNICIAN', 'ADMIN')
def decode_firmware_frame():
    """Decode raw appliance serial telemetry hexadecimal packet."""
    data = request.get_json() or {}
    hex_frame = data.get('hex_frame', '')
    if not hex_frame:
        return api_error("Missing hex_frame parameter", status_code=400)

    result = appliance_firmware_diagnostics.decode_raw_telemetry_frame(hex_frame)
    return api_response(result)


@advanced_diagnostics_bp.route('/firmware/ntc-eval', methods=['POST'])
@roles_required('TECHNICIAN', 'ADMIN')
def evaluate_ntc_probe():
    """Evaluate NTC thermistor resistance against Steinhart-Hart curve."""
    data = request.get_json() or {}
    try:
        r_ohms = float(data.get('measured_resistance_ohms', 10000.0))
        ambient = float(data.get('expected_ambient_c', 25.0))
    except (ValueError, TypeError):
        return api_error("Invalid thermistor probe readings", status_code=400)

    result = appliance_firmware_diagnostics.evaluate_ntc_thermistor(r_ohms, ambient)
    return api_response(result)


@advanced_diagnostics_bp.route('/firmware/service-mode/<appliance_type>', methods=['GET'])
@roles_required('TECHNICIAN', 'ADMIN')
def get_service_mode_guide(appliance_type):
    """Retrieve OEM technician key combo and test sequence."""
    result = appliance_firmware_diagnostics.get_service_mode_guide(appliance_type)
    return api_response(result)


# --------------------------------------------------------------------------
# Fleet Route Optimization Endpoints
# --------------------------------------------------------------------------

@advanced_diagnostics_bp.route('/fleet/optimize-route', methods=['POST'])
@roles_required('TECHNICIAN', 'ADMIN')
def optimize_fleet_route():
    """Optimize multi-job technician daily route itinerary with 2-opt."""
    data = request.get_json() or {}
    try:
        start_lat = float(data.get('start_lat', 16.5062))
        start_lon = float(data.get('start_lon', 80.6480))
        departure_hour = float(data.get('departure_hour', 9.0))
        jobs = data.get('jobs', [])
    except (ValueError, TypeError):
        return api_error("Invalid route parameters", status_code=400)

    result = fleet_dispatch_optimizer.solve_single_technician_route_2opt(
        start_lat, start_lon, jobs, departure_hour
    )
    return api_response(result)


@advanced_diagnostics_bp.route('/fleet/match-urgent-ticket', methods=['POST'])
@roles_required('TECHNICIAN', 'ADMIN')
def match_urgent_ticket():
    """Evaluate and rank technicians for an urgent dispatch ticket."""
    data = request.get_json() or {}
    ticket = data.get('ticket', {})
    technicians = data.get('technicians', [])
    result = fleet_dispatch_optimizer.match_technicians_to_urgent_ticket(ticket, technicians)
    return api_response(result)


# --------------------------------------------------------------------------
# Acoustic DSP Audio Classifier Endpoints
# --------------------------------------------------------------------------

@advanced_diagnostics_bp.route('/acoustic/classify', methods=['POST'])
@roles_required('TECHNICIAN', 'ADMIN')
def classify_audio_telemetry():
    """Analyze audio PCM samples for mechanical anomalies, bearing wear, and cavitation."""
    data = request.get_json() or {}
    samples = data.get('samples', [])
    rpm = float(data.get('motor_rpm', 1200.0))
    result = acoustic_dsp_classifier.classify_acoustic_telemetry(samples, rpm)
    return api_response(result)


# --------------------------------------------------------------------------
# Escrow Ledger Endpoints
# --------------------------------------------------------------------------

@advanced_diagnostics_bp.route('/escrow/invoice-breakdown', methods=['POST'])
@admin_required
def calculate_invoice_breakdown():
    """Calculate GST tax, platform commission, and technician net disbursement."""
    data = request.get_json() or {}
    try:
        labor = float(data.get('labor_amount', 450.0))
        parts = float(data.get('parts_amount', 0.0))
        interstate = bool(data.get('is_interstate', False))
        tier = str(data.get('technician_tier', 'BRONZE'))
    except (ValueError, TypeError):
        return api_error("Invalid invoice amounts", status_code=400)

    result = escrow_accounting_ledger.calculate_invoice_breakdown(labor, parts, interstate, tier)
    return api_response(result)


@advanced_diagnostics_bp.route('/escrow/trial-balance', methods=['GET'])
@admin_required
def get_escrow_trial_balance():
    """Retrieve current double-entry general ledger trial balance."""
    result = escrow_accounting_ledger.get_trial_balance()
    return api_response(result)
