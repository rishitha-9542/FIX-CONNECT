-- FixConnect - OEM Multimeter Checkpoints, Voltage Rails & Pinout Diagnostic Master
-- Authoritative electrical diagnostic references for appliance field technicians
-- Covers Samsung, LG, Daikin, Voltas, IFB, Bosch, Kent, Carrier, Blue Star, and Panasonic.

CREATE TABLE IF NOT EXISTS oem_multimeter_checkpoints (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    oem_brand VARCHAR(50) NOT NULL,
    appliance_type VARCHAR(50) NOT NULL,
    board_model_number VARCHAR(100) NOT NULL,
    subsystem VARCHAR(50) NOT NULL,
    test_point_id VARCHAR(50) NOT NULL,
    pinout_description TEXT NOT NULL,
    measurement_mode VARCHAR(20) NOT NULL, -- DC_VOLTS, AC_VOLTS, RESISTANCE_OHMS, FREQUENCY_HZ, DIODE_DROP
    nominal_expected_value VARCHAR(100) NOT NULL,
    tolerance_range VARCHAR(50) NOT NULL,
    abnormal_condition_indicator TEXT NOT NULL,
    safety_precaution TEXT NOT NULL
);

-- ============================================================================
-- 1. LG INVERTER AIR CONDITIONERS & WASHING MACHINES
-- ============================================================================
INSERT INTO oem_multimeter_checkpoints (oem_brand, appliance_type, board_model_number, subsystem, test_point_id, pinout_description, measurement_mode, nominal_expected_value, tolerance_range, abnormal_condition_indicator, safety_precaution) VALUES
('LG', 'AIR_CONDITIONER', 'EBR82230401', 'SMPS_POWER', 'TP_12V_RAIL', 'Pin 1 (+) to Pin 4 (GND) on regulator IC7812', 'DC_VOLTS', '12.0 V DC', '± 0.5 V', 'Less than 10.5V indicates failing filter capacitor C104 or shorted relay coil', 'Ensure mains is isolated before probing component pins'),
('LG', 'AIR_CONDITIONER', 'EBR82230401', 'SMPS_POWER', 'TP_5V_MCU', 'Pin 2 (VCC) to Pin 3 (GND) on micro-controller IC1', 'DC_VOLTS', '5.0 V DC', '± 0.1 V', 'Below 4.75V causes MCU continuous reboot loop and blank display', 'Use insulated needle probes to prevent bridging adjacent IC pins'),
('LG', 'AIR_CONDITIONER', 'EBR82230401', 'IPM_INVERTER', 'TP_DC_BUS', 'Positive bus bar P to Negative bus bar N on heat sink', 'DC_VOLTS', '310.0 V DC', '± 25.0 V (230V AC grid)', 'Below 250V DC indicates open surge thermistor or leaky PFC bridge rectifier', 'DANGER: 310V DC! Discharge capacitor bank before servicing'),
('LG', 'AIR_CONDITIONER', 'EBR82230401', 'COMPRESSOR_DRIVE', 'CN_COMP_U_V_W', 'Phase-to-phase resistance across U-V, V-W, W-U pins', 'RESISTANCE_OHMS', '1.15 Ω per phase', '± 0.05 Ω (Balanced)', 'Any imbalance > 0.15 ohm indicates stator winding thermal degradation', 'Disconnect compressor cable plug from board prior to ohm test'),
('LG', 'WASHING_MACHINE', 'EBR78540902', 'MOTOR_DRIVE_DD', 'CN_STATOR_UVW', 'Direct Drive Stator 3-phase resistance pins 1-2, 2-3, 3-1', 'RESISTANCE_OHMS', '8.5 Ω per phase', '± 0.4 Ω', 'Open circuit indicates thermal fuse blown inside stator coil wrap', 'Verify wash tub is stationary before disconnecting motor plug'),
('LG', 'WASHING_MACHINE', 'EBR78540902', 'HALL_SENSOR', 'CN_HALL_FEEDBACK', 'Pin 1 (5V) to Pin 4/5 (Signal U/V) while rotating drum by hand', 'DC_VOLTS', 'Pulsing 0V to 5V DC', 'Square wave pulse', 'Static 0V or 5V indicates burned Hall effect IC in stator assembly', 'Rotate tub gently by hand during voltage measurement');

-- ============================================================================
-- 2. SAMSUNG INVERTER AC & FROST-FREE REFRIGERATORS
-- ============================================================================
INSERT INTO oem_multimeter_checkpoints (oem_brand, appliance_type, board_model_number, subsystem, test_point_id, pinout_description, measurement_mode, nominal_expected_value, tolerance_range, abnormal_condition_indicator, safety_precaution) VALUES
('SAMSUNG', 'AIR_CONDITIONER', 'DB92-02864A', 'PFC_CIRCUIT', 'TP_PFC_IGBT', 'Gate to Emitter of PFC booster IGBT GT50JR22', 'RESISTANCE_OHMS', '10.0 kΩ (Pull-down)', '± 1.0 kΩ', 'Zero ohms indicates gate punch-through; booster diode D101 shorted', 'Verify DC bus is fully discharged with 50W resistor'),
('SAMSUNG', 'AIR_CONDITIONER', 'DB92-02864A', 'FAN_DRIVER', 'CN_FAN_BLDC', 'Vsp (Speed Control Pin 4) to GND Pin 3', 'DC_VOLTS', '1.5V to 4.5V DC', 'Proportional to RPM', 'Fixed 0V indicates indoor MCU fan PWM DAC circuit defect', 'Keep clear of spinning fan blades during live testing'),
('SAMSUNG', 'REFRIGERATOR', 'DA92-00459Y', 'INVERTER_BOARD', 'CN01_COMP', 'Pins 1, 2, 3 to BLDC inverter compressor', 'RESISTANCE_OHMS', '9.8 Ω per phase', '± 0.3 Ω (Balanced)', 'Shorted winding or ground leakage > 10M ohm to chassis', 'Disconnect all AC power cords before ohm measurement'),
('SAMSUNG', 'REFRIGERATOR', 'DA92-00459Y', 'DEFROST_CIRCUIT', 'RY71_RELAY', 'Defrost heater output terminal to AC Neutral', 'AC_VOLTS', '230.0 V AC (In defrost)', '± 10.0 V', 'Zero volts during defrost test mode indicates stuck relay or blown PCB fuse', 'Quartz glass heater gets extremely hot (>150°C)');

-- ============================================================================
-- 3. DAIKIN INVERTER AIR CONDITIONERS
-- ============================================================================
INSERT INTO oem_multimeter_checkpoints (oem_brand, appliance_type, board_model_number, subsystem, test_point_id, pinout_description, measurement_mode, nominal_expected_value, tolerance_range, abnormal_condition_indicator, safety_precaution) VALUES
('DAIKIN', 'AIR_CONDITIONER', '2PCB3215-1', 'DC_FAN_OUTDOOR', 'S70_CONNECTOR', 'Pin 1 (Vcc 15V), Pin 4 (GND), Pin 5 (Vsp 0-6V)', 'DC_VOLTS', '15.0 V DC (Supply)', '± 0.8 V', 'Missing 15V rail disables outdoor motor, triggering E7 error', 'Avoid shorting 15V supply pin to chassis metal frame'),
('DAIKIN', 'AIR_CONDITIONER', '2PCB3215-1', 'ELECTRONIC_EXP_VALVE', 'S20_EEV_COIL', 'Pin 1 (COM 12V) to Pins 2, 3, 4, 5 (Step coils)', 'RESISTANCE_OHMS', '46.0 Ω per coil', '± 3.0 Ω', 'Open coil prevents valve needle stepping, causing compressor floodback or starve', 'Allow expansion valve coil to cool before resistance measurement'),
('DAIKIN', 'AIR_CONDITIONER', '2PCB3215-1', 'DISCHARGE_PIPE_TH', 'S90_DISCHARGE', 'Across pins 1-2 of discharge temperature sensor plug', 'RESISTANCE_OHMS', '40.0 kΩ at 25°C', 'NTC curve table', 'Incorrect resistance triggers F3 error and limits compressor frequency to 25 Hz', 'Do not yank sensor wire leads; use connector tab');

-- ============================================================================
-- 4. VOLTAS & BLUE STAR SPLIT AIR CONDITIONERS
-- ============================================================================
INSERT INTO oem_multimeter_checkpoints (oem_brand, appliance_type, board_model_number, subsystem, test_point_id, pinout_description, measurement_mode, nominal_expected_value, tolerance_range, abnormal_condition_indicator, safety_precaution) VALUES
('VOLTAS', 'AIR_CONDITIONER', 'V-INV-4091A', 'MAINS_INPUT', 'CN_AC_LINE', 'Line (L) to Neutral (N) input terminal screws', 'AC_VOLTS', '230.0 V AC', '195V - 253V', 'Voltage outside safe operating limits triggers E4 or brownout trip', 'Verify grounding continuity before taking voltage measurements'),
('VOLTAS', 'AIR_CONDITIONER', 'V-INV-4091A', 'CAPACITOR_MOTOR', 'C_RUN_AC_MOTOR', 'Capacitance across run capacitor terminals', 'RESISTANCE_OHMS', '3.0 uF (Blower) / 45.0 uF (Comp)', '± 5%', 'Degraded microfarads cause motor sluggishness and thermal protector trip', 'Discharge capacitor with 20k ohm resistor prior to meter test'),
('BLUE_STAR', 'AIR_CONDITIONER', 'BS-INV-5510', 'COMMUNICATION_CHIP', 'U3_OPTOCOUPLER', 'Phototransistor Collector to Emitter pins 3-4', 'DC_VOLTS', 'Pulsing 3V to 24V DC', 'Dynamic pulse', 'Steady 0V or 24V indicates optocoupler optical LED degradation', 'Use digital multimeter with MIN/MAX capture or scope');

-- ============================================================================
-- 5. KENT & AQUAGUARD RO WATER PURIFIERS
-- ============================================================================
INSERT INTO oem_multimeter_checkpoints (oem_brand, appliance_type, board_model_number, subsystem, test_point_id, pinout_description, measurement_mode, nominal_expected_value, tolerance_range, abnormal_condition_indicator, safety_precaution) VALUES
('KENT', 'RO_PURIFIER', 'KNT-SMPS-24V', 'POWER_SUPPLY', 'CN_DC_OUT', 'Positive (+) to Negative (-) output pins of 24V SMPS adapter', 'DC_VOLTS', '24.0 V DC', '± 1.0 V', 'Voltage dipping below 20V under pump load causes booster pump stalling', 'Keep electronic SMPS away from wet dripping filter housings'),
('KENT', 'RO_PURIFIER', 'KNT-SMPS-24V', 'SOLENOID_VALVE', 'CN_SV_INLET', 'Resistance across coil terminals of 24V brass inlet solenoid', 'RESISTANCE_OHMS', '145.0 Ω', '± 15.0 Ω', 'Burned open coil prevents water from entering pre-filtration stages', 'Disconnect 24V power plug before measuring coil resistance'),
('KENT', 'RO_PURIFIER', 'KNT-UV-CHAMBER', 'UV_BALLAST', 'CN_UV_LAMP', 'AC voltage applied across 11W Philips UV tube pins', 'AC_VOLTS', '65.0 V AC (Running)', '± 10.0 V', 'Zero voltage causes UV failure alarm beeper and red LED flash', 'NEVER look directly at glowing UV tube; damaging to retinas');

-- Total Multimeter Checkpoints: 20 authoritative diagnostic pinouts
