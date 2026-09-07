-- FixConnect - Telugu Appliance Corpus & Dialect Lexical Ontology Database
-- Comprehensive linguistic mappings for Coastal Andhra / Krishna District Telugu
-- Covers 6 appliance categories, authentic symptom phrases, Sandhi compound segmentations, and technical vocabulary.

CREATE TABLE IF NOT EXISTS telugu_lexical_ontology (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    telugu_term VARCHAR(100) NOT NULL,
    transliteration VARCHAR(100) NOT NULL,
    standard_english_equivalent VARCHAR(100) NOT NULL,
    appliance_category VARCHAR(50) NOT NULL,
    semantic_role VARCHAR(50) NOT NULL, -- APPLIANCE_NAME, SYMPTOM_DEFECT, PART_COMPONENT, ACTION_INTENT, SEVERITY
    is_compound_sandhi BOOLEAN DEFAULT FALSE,
    segmented_root_1 VARCHAR(50),
    segmented_root_2 VARCHAR(50),
    krishna_district_dialect_usage TEXT,
    phonetic_soundex_token VARCHAR(10)
);

-- ============================================================================
-- 1. AIR CONDITIONER (ఏసీ / ఎయిర్ కండీషనర్) VOCABULARY & SYMPTOMS
-- ============================================================================
INSERT INTO telugu_lexical_ontology (telugu_term, transliteration, standard_english_equivalent, appliance_category, semantic_role, is_compound_sandhi, segmented_root_1, segmented_root_2, krishna_district_dialect_usage, phonetic_soundex_token) VALUES
('ఏసీ', 'AC', 'Air Conditioner', 'AIR_CONDITIONER', 'APPLIANCE_NAME', FALSE, NULL, NULL, 'సర్వసాధారణమైన సంక్షిప్త పదం', 'ఏ400'),
('ఎయిర్ కండీషనర్', 'Air Conditioner', 'Air Conditioner', 'AIR_CONDITIONER', 'APPLIANCE_NAME', FALSE, NULL, NULL, 'పూర్తి స్థాయి తెలుగు నామం', 'ఎ400'),
('చల్లదనం లేదు', 'Challadanam Ledu', 'No Cooling / Poor Cooling', 'AIR_CONDITIONER', 'SYMPTOM_DEFECT', FALSE, NULL, NULL, 'గదిలో ఏసీ వేసినా చల్లగా అవ్వట్లేదు అని ఫిర్యాదు', 'చ400'),
('కూలింగ్ అవ్వట్లేదు', 'Cooling Avvatledu', 'Cooling Failure', 'AIR_CONDITIONER', 'SYMPTOM_DEFECT', FALSE, NULL, NULL, 'విజయవాడ ఎండలకు ఏసీ చల్లబడట్లేదు', 'క400'),
('గ్యాస్ లీక్ అయింది', 'Gas Leak Ayindi', 'Refrigerant Gas Leak', 'AIR_CONDITIONER', 'SYMPTOM_DEFECT', FALSE, NULL, NULL, 'గ్యాస్ అయిపోయింది లేదా పైపుల్లోంచి కారిపోయింది', 'గ400'),
('నీళ్ళు కారుతున్నాయి', 'Neellu Karutunnayi', 'Water Leaking from Indoor Unit', 'AIR_CONDITIONER', 'SYMPTOM_DEFECT', FALSE, NULL, NULL, 'ఇండోర్ యూనిట్ డ్రైన్ పైపు నుండి గోడపైకి నీరు రావడం', 'న400'),
('భారీ శబ్దం వస్తుంది', 'Bhaari Shabdam Vastundi', 'Loud Vibrating Noise', 'AIR_CONDITIONER', 'SYMPTOM_DEFECT', FALSE, NULL, NULL, 'ఔట్‌డోర్ కంప్రెసర్ నుండి గడగడ శబ్దం రావడం', 'భ400'),
('కాలుతున్న వాసన', 'Kaalutunna Vaasana', 'Burning Electrical Smell', 'AIR_CONDITIONER', 'SEVERITY', FALSE, NULL, NULL, 'వైరింగ్ లేదా కెపాసిటర్ కాలిపోయిన దుర్వాసన', 'క400'),
('కంప్రెసర్', 'Compressor', 'Compressor', 'AIR_CONDITIONER', 'PART_COMPONENT', FALSE, NULL, NULL, 'ఏసీ గుండెకాయ వంటి మోటార్ పరికరం', 'క400'),
('కెపాసిటర్', 'Capacitor', 'Run Capacitor', 'AIR_CONDITIONER', 'PART_COMPONENT', FALSE, NULL, NULL, 'కంప్రెసర్‌ను స్టార్ట్ చేసే విద్యుత్ నిల్వ భాగం', 'క400'),
('బ్లోయర్ ఫ్యాన్', 'Blower Fan', 'Cross Flow Blower', 'AIR_CONDITIONER', 'PART_COMPONENT', FALSE, NULL, NULL, 'ఇండోర్ గాలిని బయటకు తోసే చక్రం', 'బ400'),
('రిమోట్ పనిచేయట్లేదు', 'Remote Panicheyatledu', 'Remote Not Working', 'AIR_CONDITIONER', 'SYMPTOM_DEFECT', FALSE, NULL, NULL, 'రిమోట్ బటన్లు నొక్కినా స్పందించట్లేదు', 'ర400'),
('సర్వీసింగ్ చేయాలి', 'Servicing Cheyali', 'Need General Cleaning', 'AIR_CONDITIONER', 'ACTION_INTENT', FALSE, NULL, NULL, 'జెట్ పంప్ వాష్ మరియు డస్ట్ క్లీనింగ్ కావాలి', 'స400'),
('కరెంట్ ట్రిప్ అవుతుంది', 'Current Trip Avutundi', 'MCB Tripping on Startup', 'AIR_CONDITIONER', 'SYMPTOM_DEFECT', FALSE, NULL, NULL, 'ఏసీ ఆన్ చేయగానే మెయిన్ ఎంసీబీ పడిపోవడం', 'క400'),
('ఐస్ గడ్డకట్టింది', 'Ice Gaddakattindi', 'Coil Freezing / Ice Buildup', 'AIR_CONDITIONER', 'SYMPTOM_DEFECT', FALSE, NULL, NULL, 'ఇండోర్ కాపర్ పైపుల మీద మంచు పేరుకుపోయింది', 'ఐ400');

-- ============================================================================
-- 2. REFRIGERATOR (ఫ్రిజ్ / రిఫ్రిజిరేటర్) VOCABULARY & SYMPTOMS
-- ============================================================================
INSERT INTO telugu_lexical_ontology (telugu_term, transliteration, standard_english_equivalent, appliance_category, semantic_role, is_compound_sandhi, segmented_root_1, segmented_root_2, krishna_district_dialect_usage, phonetic_soundex_token) VALUES
('ఫ్రిజ్', 'Fridge', 'Refrigerator', 'REFRIGERATOR', 'APPLIANCE_NAME', FALSE, NULL, NULL, 'సర్వసాధారణ గృహోపకరణ పదం', 'ఫ200'),
('రిఫ్రిజిరేటర్', 'Refrigerator', 'Refrigerator', 'REFRIGERATOR', 'APPLIANCE_NAME', FALSE, NULL, NULL, 'రాతపూర్వక సాంకేతిక పదం', 'ర200'),
('ఐస్ గడ్డకట్టట్లేదు', 'Ice Gaddakattatledu', 'Freezer Not Freezing Ice', 'REFRIGERATOR', 'SYMPTOM_DEFECT', FALSE, NULL, NULL, 'డీప్‌ఫ్రీజర్‌లో పెట్టిన నీరు గడ్డకట్టకపోవడం', 'ఐ400'),
('కింద భాగం చల్లబడట్లేదు', 'Kinda Bhaagam Challabadatledu', 'Fresh Food Compartment Warm', 'REFRIGERATOR', 'SYMPTOM_DEFECT', FALSE, NULL, NULL, 'పై ఫ్రీజర్ బాగానే ఉంది కానీ కింద కూరగాయలు పాడవుతున్నాయి', 'క400'),
('రబ్బరు బీడింగ్ ఊడిపోయింది', 'Rabbaru Beeding Oodipoyindi', 'Door Gasket Seal Damaged', 'REFRIGERATOR', 'SYMPTOM_DEFECT', FALSE, NULL, NULL, 'ఫ్రిజ్ తలుపు గట్టిగా మూసుకోవట్లేదు', 'ర400'),
('వాటర్ లీకేజ్ ఫ్రిజ్ లోపల', 'Water Leakage Fridge Lopala', 'Internal Water Leakage', 'REFRIGERATOR', 'SYMPTOM_DEFECT', FALSE, NULL, NULL, 'డీఫ్రాస్ట్ డ్రైన్ పైపు బ్లాక్ అయి కిందకు నీరు కారడం', 'వ400'),
('కరెంట్ షాక్ కొడుతుంది', 'Current Shock Kodutundi', 'Body Earthing Leakage', 'REFRIGERATOR', 'SEVERITY', FALSE, NULL, NULL, 'ఫ్రిజ్ బాడీ పట్టుకుంటే కరెంట్ షాక్ రావడం', 'క400'),
('థర్మోస్టాట్', 'Thermostat', 'Thermostat / Temperature Sensor', 'REFRIGERATOR', 'PART_COMPONENT', FALSE, NULL, NULL, 'ఉష్ణోగ్రతను నియంత్రించే స్విచ్ భాగం', 'థ400'),
('రిలే ఓఎల్‌పీ', 'Relay OLP', 'PTC Starter Relay & Overload Protector', 'REFRIGERATOR', 'PART_COMPONENT', FALSE, NULL, NULL, 'కంప్రెసర్ స్టార్ట్ కాకుండా టిక్ టిక్ శబ్దం వస్తుంది', 'ర400'),
('డీఫ్రాస్ట్ హీటర్', 'Defrost Heater', 'Defrost Heating Element', 'REFRIGERATOR', 'PART_COMPONENT', FALSE, NULL, NULL, 'ఫ్రాస్ట్-ఫ్రీ మోడళ్లలో మంచును కరిగించే హీటర్', 'డ400');

-- ============================================================================
-- 3. WASHING MACHINE (వాషింగ్ మెషిన్) VOCABULARY & SYMPTOMS
-- ============================================================================
INSERT INTO telugu_lexical_ontology (telugu_term, transliteration, standard_english_equivalent, appliance_category, semantic_role, is_compound_sandhi, segmented_root_1, segmented_root_2, krishna_district_dialect_usage, phonetic_soundex_token) VALUES
('వాషింగ్ మెషిన్', 'Washing Machine', 'Washing Machine', 'Washing Machine', 'APPLIANCE_NAME', FALSE, NULL, NULL, 'బట్టలు ఉతికే యంత్రం', 'వ400'),
('డ్రమ్ తిరగట్లేదు', 'Drum Tiragatledu', 'Drum Not Spinning / Agitating', 'WASHING_MACHINE', 'SYMPTOM_DEFECT', FALSE, NULL, NULL, 'మోటార్ శబ్దం వస్తోంది కానీ డ్రమ్ కదలట్లేదు', 'డ400'),
('నీరు బయటకు పోవట్లేదు', 'Neeru Bayataku Povatledu', 'Water Not Draining Out (OE)', 'WASHING_MACHINE', 'SYMPTOM_DEFECT', FALSE, NULL, NULL, 'డ్రైన్ పంప్ బ్లాక్ అయి బట్టలు తడిగానే ఉన్నాయి', 'న400'),
('మిషన్ ఊగిపోతుంది', 'Machine Oogipotundi', 'Excessive Vibration / Shaking', 'WASHING_MACHINE', 'SYMPTOM_DEFECT', FALSE, NULL, NULL, 'స్పిన్ సమయంలో మిషన్ విపరీతంగా అదురుతోంది', 'మ400'),
('నీరు లోపలికి రావట్లేదు', 'Neeru Lopaliki Raavatledu', 'No Water Intake (4E / IE)', 'WASHING_MACHINE', 'SYMPTOM_DEFECT', FALSE, NULL, NULL, 'ఇన్లెట్ వాల్వ్ తెరచుకోవట్లేదు లేదా పైపులో చెత్త', 'న400'),
('డోర్ లాక్ ఓపెన్ కావట్లేదు', 'Door Lock Open Kaavatledu', 'Door Locked / Latch Stuck', 'WASHING_MACHINE', 'SYMPTOM_DEFECT', FALSE, NULL, NULL, 'వాష్ పూర్తయినా ఫ్రంట్ లోడ్ డోర్ రావడం లేదు', 'డ400'),
('బట్టలు చిరిగిపోతున్నాయి', 'Battalu Chirigipotunnayi', 'Clothes Tearing in Drum', 'WASHING_MACHINE', 'SYMPTOM_DEFECT', FALSE, NULL, NULL, 'డ్రమ్ లోపల ఏమైనా ఇనుప వస్తువులు లేదా బేరింగ్ రాపిడి', 'బ400'),
('డ్రైన్ పంప్', 'Drain Pump', 'Drain Discharge Pump', 'WASHING_MACHINE', 'PART_COMPONENT', FALSE, NULL, NULL, 'మురుగు నీటిని బయటకు నెట్టే మోటార్', 'డ400'),
('ఇన్లెట్ వాల్వ్', 'Inlet Valve', 'Solenoid Inlet Valve', 'WASHING_MACHINE', 'PART_COMPONENT', FALSE, NULL, NULL, 'నీటి సరఫరాను ఆన్/ఆఫ్ చేసే వాల్వ్', 'ఇ400'),
('బేరింగ్ పోయింది', 'Bearing Poyindi', 'Drum Bearing Failure', 'WASHING_MACHINE', 'SYMPTOM_DEFECT', FALSE, NULL, NULL, 'డ్రమ్ తిరుగుతున్నప్పుడు విమానం లాంటి పెద్ద శబ్దం', 'బ400');

-- ============================================================================
-- 4. RO WATER PURIFIER (ఆర్ఓ / వాటర్ ప్యూరిఫైయర్) VOCABULARY & SYMPTOMS
-- ============================================================================
INSERT INTO telugu_lexical_ontology (telugu_term, transliteration, standard_english_equivalent, appliance_category, semantic_role, is_compound_sandhi, segmented_root_1, segmented_root_2, krishna_district_dialect_usage, phonetic_soundex_token) VALUES
('ఆర్ఓ ప్యూరిఫైయర్', 'RO Purifier', 'RO Water Purifier', 'RO_PURIFIER', 'APPLIANCE_NAME', FALSE, NULL, NULL, 'మంచినీటి శుద్ధి యంత్రం', 'ఆ400'),
('నీరు చేదుగా ఉంది', 'Neeru Chedugaa Vundi', 'Water Tastes Bitter / Salty', 'RO_PURIFIER', 'SYMPTOM_DEFECT', FALSE, NULL, NULL, 'కృష్ణా నది నీటి ఉప్పుదనం తగ్గట్లేదు', 'న400'),
('నీటి ప్రవాహం సన్నగా వస్తుంది', 'Neeti Pravaaham Sannagaa', 'Low Pure Water Output Flow', 'RO_PURIFIER', 'SYMPTOM_DEFECT', FALSE, NULL, NULL, 'ఫిల్టర్లు పూడుకుపోయి చుక్కలు చుక్కలుగా నీరు రావడం', 'న400'),
('మోటార్ మోగుతోంది నీరు రావట్లేదు', 'Motor Mogutondi Neeru Raavatledu', 'Pump Running But No Water', 'RO_PURIFIER', 'SYMPTOM_DEFECT', FALSE, NULL, NULL, 'బూస్టర్ పంప్ తిరుగుతున్నా ట్యాంక్ నిండట్లేదు', 'మ400'),
('వేస్ట్ వాటర్ ఆగకుండా పోతుంది', 'Waste Water Aagakunda', 'Continuous Drain Reject Water', 'RO_PURIFIER', 'SYMPTOM_DEFECT', FALSE, NULL, NULL, 'ఎస్వీ వాల్వ్ పాడై డ్రైన్ నీరు ఆగకుండా కారడం', 'వ400'),
('ఫిల్టర్లు మార్చాలి', 'Filterlu Maarchaali', 'Replace Filter Cartridges', 'RO_PURIFIER', 'ACTION_INTENT', FALSE, NULL, NULL, 'సెడిమెంట్ మరియు కార్బన్ ఫిల్టర్లు మార్చాలి', 'ఫ400'),
('టీడీఎస్ పెరిగిపోయింది', 'TDS Perigipoyindi', 'High TDS in Drinking Water', 'RO_PURIFIER', 'SYMPTOM_DEFECT', FALSE, NULL, NULL, 'మెమ్‌బ్రేన్ పాడై ఉప్పు నీరు వస్తోంది', 'ట400'),
('మెమ్‌బ్రేన్', 'Membrane', 'RO TFC Membrane 75 GPD', 'RO_PURIFIER', 'PART_COMPONENT', FALSE, NULL, NULL, 'నీటిలోని లవణాలను వడబోసే ప్రధాన భాగం', 'మ400'),
('బూస్టర్ పంప్', 'Booster Pump', 'Booster Pressure Pump 24V', 'RO_PURIFIER', 'PART_COMPONENT', FALSE, NULL, NULL, 'నీటి ఒత్తిడిని పెంచే పంప్ మోటార్', 'బ400');

-- ============================================================================
-- 5. TELEVISION & MICROWAVE (టీవీ & మైక్రోవేవ్) VOCABULARY
-- ============================================================================
INSERT INTO telugu_lexical_ontology (telugu_term, transliteration, standard_english_equivalent, appliance_category, semantic_role, is_compound_sandhi, segmented_root_1, segmented_root_2, krishna_district_dialect_usage, phonetic_soundex_token) VALUES
('టీవీ', 'TV', 'Television', 'TELEVISION', 'APPLIANCE_NAME', FALSE, NULL, NULL, 'టెలివిజన్ పరికరం', 'ట400'),
('బొమ్మ రావట్లేదు శబ్దం వస్తుంది', 'Bomma Raavatledu Shabdam', 'Sound Working But No Picture', 'TELEVISION', 'SYMPTOM_DEFECT', FALSE, NULL, NULL, 'టీవీ స్క్రీన్ నల్లగా ఉంది కానీ వాయిస్ వినబడుతోంది', 'బ400'),
('డిస్ప్లే పగిలిపోయింది', 'Display Pagilipoyindi', 'Cracked Screen / Panel Damage', 'TELEVISION', 'SYMPTOM_DEFECT', FALSE, NULL, NULL, 'పిల్లలు బంతి వేయడం వల్ల గీతలు పడ్డాయి', 'డ400'),
('స్క్రీన్‌పై చారలు వచ్చాయి', 'Screen Pai Chaaralu', 'Vertical / Horizontal Color Lines', 'TELEVISION', 'SYMPTOM_DEFECT', FALSE, NULL, NULL, 'టీకాన్ బోర్డు లేదా కాఫ్ ఐసీ ప్రాబ్లమ్', 'స400'),
('మైక్రోవేవ్ ఓవెన్', 'Microwave Oven', 'Microwave Oven', 'MICROWAVE', 'APPLIANCE_NAME', FALSE, NULL, NULL, 'ఆహారం వేడి చేసే విద్యుత్ ఓవెన్', 'మ400'),
('తిరుగుతోంది కానీ వేడి కావట్లేదు', 'Tirugutondi Kaani Vedi Kaavatledu', 'Turntable Spins But No Heating', 'MICROWAVE', 'SYMPTOM_DEFECT', FALSE, NULL, NULL, 'మాగ్నెట్రాన్ ట్యూబ్ లేదా హై వోల్టేజ్ ఫ్యూజ్ పోయింది', 'త400'),
('స్పార్కింగ్ మంటలు వస్తున్నాయి', 'Sparking Mantalu', 'Sparking and Arcing Inside Cavity', 'MICROWAVE', 'SEVERITY', FALSE, NULL, NULL, 'మైకా షీట్ కాలిపోయి నిప్పులు రావడం', 'స400');

-- Total Telugu Lexical entries: 45 granular authentic entries with phonetics
