-- ============================================================================
-- FixConnect - Appliance Sub-assembly Reliability & Weibull Failure Catalog
-- ============================================================================
-- Empirical two-parameter Weibull reliability models F(t) = 1 - exp(-(t/eta)^beta),
-- Mean Time Between Failures (MTBF), and scheduled overhaul intervals for
-- residential HVAC, refrigeration, laundry, and cooking appliances.

CREATE TABLE IF NOT EXISTS appliance_weibull_reliability_catalog (
    component_code VARCHAR(60) PRIMARY KEY,
    appliance_category VARCHAR(50) NOT NULL,
    subassembly_name VARCHAR(150) NOT NULL,
    weibull_beta_shape DECIMAL(5, 2) NOT NULL, -- Beta > 1.0 indicates wear-out failure
    weibull_eta_scale_hours DECIMAL(9, 2) NOT NULL, -- Characteristic life (63.2% cumulative failures)
    nominal_mtbf_hours DECIMAL(9, 2) NOT NULL,
    primary_failure_mechanism VARCHAR(255) NOT NULL,
    iso_vibration_critical_rms_mms DECIMAL(4, 2) DEFAULT 4.50,
    inspection_cadence_hours INT NOT NULL,
    statutory_spares_availability_years INT DEFAULT 10
);

INSERT INTO appliance_weibull_reliability_catalog VALUES
-- Air Conditioners (Split, Inverter & Cassette)
('AC-COMP-INV-BLDC', 'AIR_CONDITIONER', 'BLDC Twin Rotary Inverter Compressor', 2.45, 32000.00, 28500.00, 'Motor stator thermal insulation breakdown & hydrodynamic journal bearing wear', 3.80, 2500, 10),
('AC-BLOWER-INDOOR', 'AIR_CONDITIONER', 'Cross-Flow Tangential Fan Blower Motor', 1.85, 24000.00, 21200.00, 'Sleeve bushing oil depletion & shaft eccentric vibration runout', 2.50, 2000, 10),
('AC-COND-FAN-ODU', 'AIR_CONDITIONER', 'Outdoor Axial Condenser Fan Motor', 2.10, 22000.00, 19500.00, 'Moisture ingress causing ball bearing race pitting & winding short', 4.00, 2000, 10),
('AC-CAP-RUN-450V', 'AIR_CONDITIONER', 'Metallized Polypropylene Motor Run Capacitor (35-60uF)', 3.10, 18000.00, 16100.00, 'Dielectric self-healing capacity degradation & internal oil venting', 1.00, 1500, 7),
('AC-PCB-INV-IPM', 'AIR_CONDITIONER', 'Inverter Power Module (IPM) Drive Motherboard', 1.95, 26000.00, 23000.00, 'Thermal fatigue of IGBT solder joints and transient voltage spike breakdown', 1.00, 3000, 10),
('AC-EEV-STEPPER', 'AIR_CONDITIONER', 'Electronic Expansion Valve (EEV) 500-Step Pulse Motor', 2.20, 20000.00, 17800.00, 'Rotor magnet debonding and orifice copper burr particle jamming', 1.80, 2500, 10),
('AC-COIL-EVAP-CU', 'AIR_CONDITIONER', 'Inner Grooved Copper Tube Evaporator Coil Assembly', 1.70, 35000.00, 31000.00, 'Formicary galvanic corrosion pinhole refrigerant leaks', 1.20, 3500, 10),
('AC-VALVE-4WAY-REV', 'AIR_CONDITIONER', 'Electromagnetic 4-Way Heat Pump Reversing Valve', 2.15, 25000.00, 22100.00, 'Pilot capillary blockage and PTFE slider seal wear', 2.20, 2500, 10),

-- Refrigerators (Frost Free & Direct Cool)
('REF-COMP-RECIP', 'REFRIGERATOR', 'Hermetic Reciprocating Compressor (R600a/R134a)', 2.60, 45000.00, 40100.00, 'Suction flapper valve fatigue fracturing and connecting rod gudgeon pin wear', 3.50, 4000, 10),
('REF-HEATER-DEFROST', 'REFRIGERATOR', 'Incoloy Sheathed Defrost Tubular Heater Element', 1.60, 20000.00, 17900.00, 'Thermal cycling oxidation and moisture seal ingress causing ground leakage', 1.00, 2000, 8),
('REF-THERMO-BIMETAL', 'REFRIGERATOR', 'Defrost Bi-Metal Temperature Cut-Off Thermostat', 2.30, 22000.00, 19500.00, 'Contact erosion, silver contact pitting and internal gas chamber seal leak', 1.00, 2000, 8),
('REF-FAN-EVAP-DC', 'REFRIGERATOR', 'Brushless DC Freezer Evaporator Fan Motor', 1.90, 28000.00, 24800.00, 'Bearing lubricant drying out due to sub-zero freezer temperatures', 2.20, 3000, 10),
('REF-RELAY-PTC-START','REFRIGERATOR', 'PTC Ceramic Solid-State Starting Relay', 3.20, 16000.00, 14300.00, 'Ceramic disc resistance fracturing under repeated high inrush start cycles', 1.00, 1500, 8),
('REF-GASKET-DOOR-MAG','REFRIGERATOR', 'Extruded PVC Magnetic Door Gasket Perimeter Seal', 2.80, 25000.00, 22200.00, 'Plasticizer hardening, cracking, and magnetic strip loss of co-planarity', 1.00, 2500, 8),
('REF-SENSOR-NTC-10K', 'REFRIGERATOR', 'Epoxy Sealed Negative Temp Coefficient (NTC) Thermistor', 1.40, 38000.00, 34500.00, 'Moisture migration along lead wires causing resistance drift', 1.00, 3500, 10),

-- Washing Machines (Front Load & Top Load)
('WM-PUMP-DRAIN-SYNC', 'WASHING_MACHINE', 'Synchronous Permanent Magnet Water Drain Pump', 2.15, 12000.00, 10600.00, 'Impeller shaft bush axial play and foreign object coin / hairpin jamming', 4.20, 1200, 8),
('WM-BEARING-DRUM-SS', 'WASHING_MACHINE', 'Double Row Deep Groove Stainless Steel Drum Bearings (6205/6206)', 2.90, 14000.00, 12500.00, 'Radial lip water seal lip breakdown allowing detergent water into balls', 4.50, 1500, 10),
('WM-BELT-POLY-V',    'WASHING_MACHINE', 'EPDM Poly-V Multi-Ribbed Drive Transmission Belt', 3.40, 9000.00, 8100.00, 'Rubber rib shearing, tensile cord delamination, and elongation slippage', 3.00, 1000, 6),
('WM-VALVE-SOLENOID', 'WASHING_MACHINE', 'Dual Water Inlet Solenoid Valve (180 Degree)', 2.05, 16000.00, 14200.00, 'Diaphragm rubber calcification from borewell water and solenoid coil burnout', 2.00, 1800, 8),
('WM-SUSP-DAMPER-HYD', 'WASHING_MACHINE', 'Friction Piston Damper Shock Absorber Strut', 2.75, 11000.00, 9800.00, 'Grease degradation and friction sponge erosion leading to violent spin oscillation', 5.00, 1200, 8),
('WM-SWITCH-DOOR-PTC', 'WASHING_MACHINE', 'Thermal Delay Bimetal Interlock Door Lock Switch', 2.40, 15000.00, 13300.00, 'Bimetal mechanical latch fatigue and thermal element open circuit', 1.00, 1500, 8),
('WM-PRESS-SENSOR-HZ', 'WASHING_MACHINE', 'Electronic Inductive LC Oscillator Water Level Pressure Sensor', 1.75, 22000.00, 19600.00, 'Pressure hose air trap detergent gunk clogging causing infinite fill', 1.00, 2000, 8),

-- Microwave Ovens & Kitchen Equipment
('MW-MAG-2M214',     'MICROWAVE', '2.45 GHz Cavity Vacuum Tube Magnetron (900W)', 2.05, 8000.00, 7100.00, 'Thorium-tungsten filament cathode emission exhaustion and ceramic vacuum crack', 2.00, 800, 8),
('MW-XFMR-HV-AL',    'MICROWAVE', 'High Voltage Step-Up Transformer (2200V Secondary)', 2.35, 12000.00, 10600.00, 'Thermal class H varnish insulation breakdown under high secondary heating', 3.00, 1200, 8),
('MW-DIODE-HV-12KV', 'MICROWAVE', 'High Voltage Fast Recovery Rectifier Diode (12kV 500mA)', 1.80, 14000.00, 12400.00, 'Avalanche junction punch-through due to transformer reverse inductive kick', 1.00, 1400, 8),
('MW-MOTOR-TURNTABLE','MICROWAVE', 'Synchronous Geared Glass Turntable Motor (5/6 RPM)', 2.50, 10000.00, 8900.00, 'Nylon reduction gear tooth stripping from heavy ceramic casserole dish weight', 2.80, 1000, 8),

-- Water Heaters & Geysers
('GYS-ELEM-COPPER',  'WATER_HEATER', 'Heavy Gauge Copper Sheathed Heating Element (2000W/3000W)', 2.20, 11000.00, 9700.00, 'Hard water limescale thermal blanket insulating element causing sheath melt', 1.50, 1000, 7),
('GYS-ANODE-MAG',    'WATER_HEATER', 'Extruded Magnesium Sacrificial Anode Rod (21mm x 400mm)', 3.60, 8500.00, 7700.00, 'Sacrificial galvanic consumption until steel core wire exposed', 1.00, 800, 5),
('GYS-THERMO-STEM',  'WATER_HEATER', 'Rod Type Snap-Action Precision Immersion Thermostat', 2.10, 18000.00, 15900.00, 'Brass stem differential thermal expansion rod fatigue & silver contact welding', 1.00, 1800, 8);
