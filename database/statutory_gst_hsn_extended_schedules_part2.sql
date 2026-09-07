-- ============================================================================
-- FixConnect - Statutory GST HSN Extended Schedules (Part 2)
-- ============================================================================
-- Detailed 8-digit Harmonized System of Nomenclature (HSN) for appliance spare parts,
-- electromechanical assemblies, refrigerants, brazing consumables, and diagnostic tools
-- under Central Goods and Services Tax Act 2017 & AP SGST Act 2017.

CREATE TABLE IF NOT EXISTS gst_hsn_extended_catalog (
    hsn_code VARCHAR(10) PRIMARY KEY,
    chapter_code VARCHAR(4) NOT NULL,
    item_category VARCHAR(60) NOT NULL,
    technical_description VARCHAR(255) NOT NULL,
    telugu_description VARCHAR(255) NOT NULL,
    hindi_description VARCHAR(255) NOT NULL,
    cgst_rate_pct DECIMAL(5, 2) DEFAULT 9.00,
    sgst_rate_pct DECIMAL(5, 2) DEFAULT 9.00,
    igst_rate_pct DECIMAL(5, 2) DEFAULT 18.00,
    unit_of_measure VARCHAR(10) DEFAULT 'NOS',
    reverse_charge_applicable BOOLEAN DEFAULT FALSE,
    statutory_notification_ref VARCHAR(100) DEFAULT 'Notif 01/2017-CT(Rate)'
);

INSERT INTO gst_hsn_extended_catalog VALUES
-- Chapter 84: Compressors, Motors, Pumps, Mechanical Components
('84143000', '84', 'COMPRESSOR_REFRIGERATION', 'Hermetic reciprocating and rotary compressors for refrigeration and air conditioning', 'శీతలీకరణ మరియు ఎయిర్ కండిషనింగ్ కోసం హెర్మెటిక్ కంప్రెసర్లు', 'प्रशीतन और एयर कंडीशनिंग के लिए हर्मेटिक कंप्रेसर', 9.00, 9.00, 18.00, 'NOS', FALSE, 'Notif 01/2017-CT(Rate)'),
('84148011', '84', 'AIR_COMPRESSOR', 'Gas compressors used in refrigerant recovery and evacuation stations', 'గ్యాస్ రికవరీ మరియు వాక్యూమ్ స్టేషన్లలో ఉపయోగించే గ్యాస్ కంప్రెసర్లు', 'गैस रिकवरी और वैक्यूम स्टेशनों में उपयोग किए जाने वाले गैस कंप्रेसर', 9.00, 9.00, 18.00, 'NOS', FALSE, 'Notif 01/2017-CT(Rate)'),
('84149011', '84', 'COMPRESSOR_PARTS', 'Piston rings, reed valves, and connecting rods for refrigeration compressors', 'కంప్రెసర్ పిస్టన్ రింగులు మరియు రీడ్ వాల్వ్‌లు', 'कंप्रेसर पिस्टन के छल्ले और रीड वाल्व', 9.00, 9.00, 18.00, 'KGS', FALSE, 'Notif 01/2017-CT(Rate)'),
('84145120', '84', 'FAN_MOTORS', 'Centrifugal and axial blower motor assemblies for split AC indoor units', 'స్ప్లిట్ ఏసీ ఇండోర్ యూనిట్ల బ్లోవర్ మోటార్లు', 'स्प्लिट एसी इनडोर यूनिट के लिए ब्लोअर मोटर असेंबली', 9.00, 9.00, 18.00, 'NOS', FALSE, 'Notif 01/2017-CT(Rate)'),
('84145910', '84', 'EXHAUST_FAN', 'Axial flow condenser cooling fan assemblies for outdoor condenser units', 'అవుట్‌డోర్ కండెన్సర్ కూలింగ్ ఫ్యాన్ అసెంబ్లీలు', 'आउटडोर कंडेनसर कूलिंग फैन असेंबली', 9.00, 9.00, 18.00, 'NOS', FALSE, 'Notif 01/2017-CT(Rate)'),
('84159000', '84', 'AC_PARTS', 'Evaporator cooling coils, condenser fin coils, and 4-way reversing valves', 'ఎవాపొరేటర్ కాయిల్స్ మరియు 4-వే రివర్సింగ్ వాల్వ్‌లు', 'इवेपोरेटर कॉइल और 4-वे रिवर्सिंग वाल्व', 14.00, 14.00, 28.00, 'NOS', FALSE, 'Notif 01/2017-CT(Rate)'),
('84189100', '84', 'REFRIGERATOR_FURNITURE', 'Molded door liners, crisper boxes, and gasket magnetic sealing strips', 'రిఫ్రిజిరేటర్ డోర్ లైనర్లు మరియు మాగ్నెటిక్ రబ్బర్ గాస్కెట్లు', 'रेफ्रिजरेटर डोर लाइनर्स और चुंबकीय रबर गास्केट', 9.00, 9.00, 18.00, 'NOS', FALSE, 'Notif 01/2017-CT(Rate)'),
('84189900', '84', 'REFRIGERATOR_PARTS', 'Defrost bi-metal thermostats, defrost heating elements, and capillary tubes', 'డీఫ్రాస్ట్ థర్మోస్టాట్‌లు, హీటింగ్ ఎలిమెంట్స్ మరియు క్యాపిల్లరీ గొట్టాలు', 'डिफ्रॉस्ट थर्मोस्टैट्स, हीटिंग तत्व और केशिका नलिकाएं', 9.00, 9.00, 18.00, 'NOS', FALSE, 'Notif 01/2017-CT(Rate)'),
('84509010', '84', 'WASHING_MACHINE_PARTS', 'Stainless steel wash drums, pulsators, agitators, and water drain pumps', 'వాషింగ్ మెషిన్ డ్రమ్ములు, పల్సేటర్లు మరియు డ్రైన్ పంపులు', 'वॉशिंग मशीन ड्रम, पल्सेटर और ड्रेन पंप', 9.00, 9.00, 18.00, 'NOS', FALSE, 'Notif 01/2017-CT(Rate)'),
('84509090', '84', 'SUSPENSION_RODS', 'Suspension damper rods, transmission clutch gears, and balance rings', 'సస్పెన్షన్ రాడ్లు మరియు ట్రాన్స్‌మిషన్ క్లచ్ గేర్లు', 'सस्पेंशन रॉड और ट्रांसमिशन क्लच गियर', 9.00, 9.00, 18.00, 'SET', FALSE, 'Notif 01/2017-CT(Rate)'),

-- Chapter 85: Electrical & Electronic Components, Sensors, Inverters, Microcontrollers
('85044090', '85', 'INVERTER_PCB', 'Intelligent Power Module (IPM) inverter motherboards for BLDC motors', 'ఇన్వర్టర్ PCB మదర్‌బోర్డులు', 'इन्वर्टर पीसीबी मदरबोर्ड', 9.00, 9.00, 18.00, 'NOS', FALSE, 'Notif 01/2017-CT(Rate)'),
('85322500', '85', 'CAPACITOR_DIELECTRIC', 'Metallized polypropylene film motor run capacitors (25uF to 60uF 450V)', 'మోటార్ రన్ కెపాసిటర్లు (25uF నుండి 60uF)', 'मोटर रन कैपेसिटर (25uF से 60uF 450V)', 9.00, 9.00, 18.00, 'NOS', FALSE, 'Notif 01/2017-CT(Rate)'),
('85364100', '85', 'OVERLOAD_RELAY', 'Thermal overload protectors (OLP) and potential starting relays', 'థర్మల్ ఓవర్‌లోడ్ ప్రొటెక్టర్లు (OLP) మరియు రిలేలు', 'थर्मल ओवरलोड प्रोटेक्टर (OLP) और रिले', 9.00, 9.00, 18.00, 'NOS', FALSE, 'Notif 01/2017-CT(Rate)'),
('85371000', '85', 'DISPLAY_CONTROLLER', 'Microcontroller user interface touch panels and digital LED displays', 'డిజిటల్ టచ్ ప్యానెల్ డిస్‌ప్లే కంట్రోలర్లు', 'डिजिटल टच पैनल डिस्प्ले कंट्रोलर', 9.00, 9.00, 18.00, 'NOS', FALSE, 'Notif 01/2017-CT(Rate)'),
('85444999', '85', 'WIRING_HARNESS', 'Flame retardant copper wiring harnesses with molded bullet connectors', 'ఫైర్ రిటార్డెంట్ కాపర్ వైరింగ్ హార్నెస్‌లు', 'अग्नि मंदक कॉपर वायरिंग हार्नेस', 9.00, 9.00, 18.00, 'MTR', FALSE, 'Notif 01/2017-CT(Rate)'),
('85168000', '85', 'HEATING_RESISTOR', 'Tubular electric heating elements for water heaters and geysers', 'గీజర్లు మరియు వాటర్ హీటర్ల కోసం హీటింగ్ ఎలిమెంట్లు', 'वॉटर हीटर और गीजर के लिए ट्यूबलर हीटिंग तत्व', 9.00, 9.00, 18.00, 'NOS', FALSE, 'Notif 01/2017-CT(Rate)'),
('85366990', '85', 'AC_CONTACTOR', 'Heavy duty 2-pole electromagnetic contactors for commercial condensing units', 'హెవీ డ్యూటీ విద్యుదయస్కాంత కాంటాక్టర్లు', 'भारी शुल्क विद्युत चुम्बकीय संपर्ककर्ता', 9.00, 9.00, 18.00, 'NOS', FALSE, 'Notif 01/2017-CT(Rate)'),
('85361010', '85', 'FUSES_CARTRIDGE', 'Ceramic fast-blow fuses (3.15A to 10A 250V) for PCB surge protection', 'PCB రక్షణ కోసం సిరామిక్ ఫ్యూజులు', 'पीसीबी सुरक्षा के लिए सिरेमिक फ्यूज', 9.00, 9.00, 18.00, 'NOS', FALSE, 'Notif 01/2017-CT(Rate)'),

-- Chapter 29 & 38: Refrigerant Gases & Synthetic Polyolester (POE) Lubricants
('29033990', '29', 'REFRIGERANT_R32', 'Pure Difluoromethane (HFC-32 / R-32) pressurized virgin gas cylinders', 'స్వచ్ఛమైన R-32 శీతలకరణి వాయువు', 'शुद्ध R-32 सर्द गैस', 9.00, 9.00, 18.00, 'KGS', FALSE, 'Notif 01/2017-CT(Rate)'),
('38247800', '38', 'REFRIGERANT_R410A', 'Near-azeotropic blend of R32 and R125 (R-410A) refrigerant cylinders', 'R-410A మిశ్రమ శీతలకరణి వాయువు సిలిండర్లు', 'R-410A सर्द गैस सिलेंडर', 9.00, 9.00, 18.00, 'KGS', FALSE, 'Notif 01/2017-CT(Rate)'),
('29033919', '29', 'REFRIGERANT_R134A', 'Tetrafluoroethane (R-134a) non-ozone depleting refrigerant canisters', 'టెట్రాఫ్లోరోఈథేన్ R-134a రిఫ్రిజిరెంట్ డబ్బాలు', 'टेट्राफ्लोरोइथेन R-134a सर्द डिब्बे', 9.00, 9.00, 18.00, 'KGS', FALSE, 'Notif 01/2017-CT(Rate)'),
('29011000', '29', 'REFRIGERANT_R600A', 'High purity Isobutane (R-600a) eco-friendly refrigerant cans', 'ఐసోబ్యూటేన్ R-600a పర్యావరణ అనుకూల గ్యాస్', 'आइसोब्यूटेन R-600a पर्यावरण के अनुकूल गैस', 9.00, 9.00, 18.00, 'KGS', FALSE, 'Notif 01/2017-CT(Rate)'),
('34031900', '34', 'COMPRESSOR_OIL_POE', 'Synthetic Polyolester (POE) refrigeration lubricant oil ISO VG 32/68', 'సింథటిక్ POE కంప్రెసర్ లూబ్రికెంట్ నూనె', 'सिंथेटिक पीओई कंप्रेसर स्नेहक तेल', 9.00, 9.00, 18.00, 'LTR', FALSE, 'Notif 01/2017-CT(Rate)'),
('28043000', '28', 'NITROGEN_GAS', 'High purity Dry Nitrogen gas for HVAC pressure leak testing and brazing purge', 'లీక్ టెస్టింగ్ కోసం డ్రై నైట్రోజన్ వాయువు', 'दबाव परीक्षण और टांकने के लिए शुष्क नाइट्रोजन गैस', 9.00, 9.00, 18.00, 'CUM', FALSE, 'Notif 01/2017-CT(Rate)'),

-- Chapter 74 & 83: Copper Tubing, Fittings, Brazing Consumables
('74111000', '74', 'COPPER_PIPE_DEOXIDIZED', 'Phosphorus deoxidized high residual phosphorus (DHP) copper tubing (1/4" to 5/8")', 'HVAC కోసం రాగి పైపు గొట్టాలు', 'एचवीएसी के लिए तांबे के पाइप और ट्यूबिंग', 9.00, 9.00, 18.00, 'KGS', FALSE, 'Notif 01/2017-CT(Rate)'),
('74122000', '74', 'COPPER_FITTINGS', 'Wrot copper flare nuts, 90-degree elbows, tees, and swaged couplers', 'రాగి ఎల్బోలు, టీస్ మరియు కప్లర్లు', 'तांबे के कोहनी, टीज़ और फ्लेयर नट', 9.00, 9.00, 18.00, 'KGS', FALSE, 'Notif 01/2017-CT(Rate)'),
('83112000', '83', 'BRAZING_ROD_SILVER', 'Copper-phosphorus silver alloy brazing filler rods (2% to 15% Silver content)', 'సిల్వర్ బ్రేజింగ్ వెల్డింగ్ రాడ్లు', 'सिल्वर ब्रेजिंग वेल्डिंग रॉड', 9.00, 9.00, 18.00, 'KGS', FALSE, 'Notif 01/2017-CT(Rate)'),
('38101010', '38', 'BRAZING_FLUX', 'Non-corrosive chemical flux paste for copper to brass brazing joints', 'బ్రేజింగ్ వెల్డింగ్ ఫ్లక్స్ పేస్ట్', 'ब्रेजिंग वेल्डिंग फ्लक्स पेस्ट', 9.00, 9.00, 18.00, 'KGS', FALSE, 'Notif 01/2017-CT(Rate)');
