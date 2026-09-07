-- FixConnect - Extended Statutory GST HSN Tariff Master Schedules
-- Detailed 8-digit CBIC Harmonized System of Nomenclature (HSN) for appliance spare parts
-- Applicable to all Andhra Pradesh state logistics, invoicing, and GSTR-1 filings.

CREATE TABLE IF NOT EXISTS gst_hsn_extended_schedules (
    hsn_code VARCHAR(10) PRIMARY KEY,
    chapter_number INTEGER NOT NULL,
    heading_number VARCHAR(4) NOT NULL,
    subheading_number VARCHAR(8) NOT NULL,
    description TEXT NOT NULL,
    standard_gst_rate DECIMAL(5, 2) DEFAULT 18.00,
    uqc_code VARCHAR(10) DEFAULT 'NOS',
    is_capital_good BOOLEAN DEFAULT FALSE,
    appliance_application VARCHAR(50) NOT NULL,
    reverse_charge BOOLEAN DEFAULT FALSE
);

INSERT INTO gst_hsn_extended_schedules (hsn_code, chapter_number, heading_number, subheading_number, description, standard_gst_rate, uqc_code, appliance_application) VALUES
('84143000', 84, '8414', '84143000', 'Compressors of a kind used in refrigerating equipment (Rotary / Reciprocating / Inverter)', 18.00, 'NOS', 'AIR_CONDITIONER_AND_FRIDGE'),
('84145910', 84, '8414', '84145910', 'Axial flow condenser fans for outdoor air conditioning units with weatherproof motor', 18.00, 'NOS', 'AIR_CONDITIONER'),
('84145920', 84, '8414', '84145920', 'Centrifugal cross-flow blower fans for indoor split air conditioner evaporators', 18.00, 'NOS', 'AIR_CONDITIONER'),
('84149011', 84, '8414', '84149011', 'Connecting rods and pistons for refrigeration reciprocating hermetic compressors', 18.00, 'NOS', 'REFRIGERATOR'),
('84149012', 84, '8414', '84149012', 'Rotary compressor vanes, eccentric shafts, and cylinder roller sleeves', 18.00, 'NOS', 'AIR_CONDITIONER'),
('84159000', 84, '8415', '84159000', 'Parts of air conditioning machines comprising copper evaporator coils and condenser coils', 18.00, 'NOS', 'AIR_CONDITIONER'),
('84189100', 84, '8418', '84189100', 'Furniture designed to receive refrigerating or freezing equipment, interior food shelves', 18.00, 'NOS', 'REFRIGERATOR'),
('84189900', 84, '8418', '84189900', 'Other parts of refrigerating equipment including copper capillary tubes and roll-bond evaporators', 18.00, 'NOS', 'REFRIGERATOR'),
('84212190', 84, '8421', '84212190', 'Other water filtering or purifying machinery and apparatus for domestic drinking water (RO Plants)', 18.00, 'NOS', 'RO_PURIFIER'),
('84219900', 84, '8421', '84219900', 'Parts of filtering or purifying machinery including spun polypropylene pre-filter cartridges', 18.00, 'NOS', 'RO_PURIFIER'),
('84509010', 84, '8450', '84509010', 'Parts of household washing machines: stainless steel perforated inner drums and pulsators', 18.00, 'NOS', 'WASHING_MACHINE'),
('84509090', 84, '8450', '84509090', 'Other parts of washing machines including outer tubs, suspension springs, and damper rods', 18.00, 'NOS', 'WASHING_MACHINE'),
('84818030', 84, '8481', '84818030', 'Industrial and domestic solenoid valves for water inlet control (2-way / 3-way 230V AC)', 18.00, 'NOS', 'WASHING_MACHINE'),
('84818090', 84, '8481', '84818090', 'Taps, cocks, valves for pipes, boiler shells, tanks and vats (Quick-connect RO fittings)', 18.00, 'NOS', 'RO_PURIFIER'),
('84821011', 84, '8482', '84821011', 'Deep groove radial ball bearings, single row (6204-2RS for front-load washing tubs)', 18.00, 'NOS', 'WASHING_MACHINE'),
('84821012', 84, '8482', '84821012', 'Deep groove radial ball bearings, single row (6205-2RS for heavy-duty front-load washers)', 18.00, 'NOS', 'WASHING_MACHINE'),
('85011019', 85, '8501', '85011019', 'Motors of an output not exceeding 37.5 W: Synchronous turntable motors for microwave ovens', 18.00, 'NOS', 'MICROWAVE'),
('85014010', 85, '8501', '85014010', 'Single phase AC universal series-wound motors for domestic automatic washing machines', 18.00, 'NOS', 'WASHING_MACHINE'),
('85044090', 85, '8504', '85044090', 'Static converters: Inverter power supply units, SMPS adapters for RO purifiers and smart TVs', 18.00, 'NOS', 'ALL_APPLIANCES'),
('85322500', 85, '8532', '85322500', 'Dielectric capacitors of metallized polypropylene: Dual motor run capacitors (45/5 uF 440V)', 18.00, 'NOS', 'AIR_CONDITIONER'),
('85340000', 85, '8534', '85340000', 'Printed circuits: Double-sided and multi-layer inverter motor control boards (Outdoor IPM)', 18.00, 'NOS', 'AIR_CONDITIONER'),
('85365090', 85, '8536', '85365090', 'Other electrical switches: Bimetallic defrost thermostats, rotary selectors, and interlock switches', 18.00, 'NOS', 'REFRIGERATOR_AND_MICROWAVE'),
('85407100', 85, '8540', '85407100', 'Continuous wave magnetron oscillator tubes for microwave ovens (2450 MHz 800W - 1000W)', 18.00, 'NOS', 'MICROWAVE'),
('85299090', 85, '8529', '85299090', 'Other parts suitable for use solely or principally with televisions: LED backlight array strips', 18.00, 'SETS', 'TELEVISION'),
('74111000', 74, '7411', '74111000', 'Tubes and pipes of refined copper (Deoxidized high phosphorus DHP for refrigerant flow lines)', 18.00, 'MTRS', 'AIR_CONDITIONER'),
('29033990', 29, '2903', '29033990', 'Fluorinated derivatives of acyclic hydrocarbons: Difluoromethane (Refrigerant Gas R-32)', 18.00, 'KGS', 'AIR_CONDITIONER'),
('38247800', 38, '3824', '38247800', 'Mixtures containing halogenated derivatives of methane, ethane or propane (R-410A Blends)', 18.00, 'KGS', 'AIR_CONDITIONER');

-- Total HSN Tariff entries: 27 statutory entries
