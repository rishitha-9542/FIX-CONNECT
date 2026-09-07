-- FixConnect - Hindi Appliance Corpus & Technical Lexicon Ontology Database
-- Comprehensive Hindi Devanagari mappings for appliance repair in Indian urban centers
-- Covers 6 appliance categories, authentic Hindi complaint phrases, component names, and diagnostic triage.

CREATE TABLE IF NOT EXISTS hindi_lexical_ontology (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    hindi_term VARCHAR(100) NOT NULL,
    transliteration VARCHAR(100) NOT NULL,
    standard_english_equivalent VARCHAR(100) NOT NULL,
    appliance_category VARCHAR(50) NOT NULL,
    semantic_role VARCHAR(50) NOT NULL, -- APPLIANCE_NAME, SYMPTOM_DEFECT, PART_COMPONENT, ACTION_INTENT, SEVERITY
    phonetic_soundex_token VARCHAR(10)
);

-- ============================================================================
-- 1. AIR CONDITIONER (एयर कंडीशनर / एसी) HINDI VOCABULARY
-- ============================================================================
INSERT INTO hindi_lexical_ontology (hindi_term, transliteration, standard_english_equivalent, appliance_category, semantic_role, phonetic_soundex_token) VALUES
('एसी', 'AC', 'Air Conditioner', 'AIR_CONDITIONER', 'APPLIANCE_NAME', 'ए400'),
('एयर कंडीशनर', 'Air Conditioner', 'Air Conditioner', 'AIR_CONDITIONER', 'APPLIANCE_NAME', 'ए400'),
('ठंडा नहीं कर रहा है', 'Thanda Nahi Kar Raha Hai', 'AC Not Cooling / Weak Airflow', 'AIR_CONDITIONER', 'SYMPTOM_DEFECT', 'ठ400'),
('कूलिंग बिल्कुल नहीं है', 'Cooling Bilkul Nahi Hai', 'Zero Cooling Effect', 'AIR_CONDITIONER', 'SYMPTOM_DEFECT', 'क400'),
('गैस खत्म हो गई', 'Gas Khatam Ho Gayi', 'Refrigerant Gas Leakage', 'AIR_CONDITIONER', 'SYMPTOM_DEFECT', 'ग400'),
('पानी टपक रहा है अंदर से', 'Paani Tapak Raha Hai', 'Water Dripping from Indoor Unit', 'AIR_CONDITIONER', 'SYMPTOM_DEFECT', 'प400'),
('बहुत तेज आवाज कर रहा है', 'Bahut Tej Aawaz', 'Loud Outdoor Compressor Noise', 'AIR_CONDITIONER', 'SYMPTOM_DEFECT', 'ब400'),
('जलने की बदबू आ रही है', 'Jalne Ki Badbu', 'Burning Electrical Insulation Smell', 'AIR_CONDITIONER', 'SEVERITY', 'ज400'),
('कंप्रेसर चालू नहीं हो रहा', 'Compressor Chalu Nahi', 'Compressor Not Starting / Trip', 'AIR_CONDITIONER', 'SYMPTOM_DEFECT', 'क400'),
('कैपेसिटर खराब हो गया', 'Capacitor Kharab', 'Degraded Run Capacitor', 'AIR_CONDITIONER', 'PART_COMPONENT', 'क400'),
('सर्विस करवानी है', 'Service Karwani Hai', 'Need Jet Foam Servicing', 'AIR_CONDITIONER', 'ACTION_INTENT', 'स400'),
('एमसीबी गिर जाती है', 'MCB Gir Jaati Hai', 'MCB Tripping on Load', 'AIR_CONDITIONER', 'SYMPTOM_DEFECT', 'म400'),
('पाइप पर बर्फ जम गई है', 'Pipe Par Barf Jam Gayi', 'Copper Pipe Ice Freezing', 'AIR_CONDITIONER', 'SYMPTOM_DEFECT', 'प400');

-- ============================================================================
-- 2. REFRIGERATOR (फ्रिज / रेफ्रिजरेटर) HINDI VOCABULARY
-- ============================================================================
INSERT INTO hindi_lexical_ontology (hindi_term, transliteration, standard_english_equivalent, appliance_category, semantic_role, phonetic_soundex_token) VALUES
('फ्रिज', 'Fridge', 'Refrigerator', 'REFRIGERATOR', 'APPLIANCE_NAME', 'फ200'),
('रेफ्रिजरेटर', 'Refrigerator', 'Refrigerator', 'REFRIGERATOR', 'APPLIANCE_NAME', 'र200'),
('बर्फ नहीं जम रही है', 'Barf Nahi Jam Rahi Hai', 'Freezer Not Freezing Ice', 'REFRIGERATOR', 'SYMPTOM_DEFECT', 'ब400'),
('नीचे ठंडा नहीं हो रहा', 'Neeche Thanda Nahi Ho Raha', 'Lower Fresh Food Cabin Warm', 'REFRIGERATOR', 'SYMPTOM_DEFECT', 'न400'),
('दरवाजे की रबड़ ढीली है', 'Darwaze Ki Rubber Dheeli', 'Door Gasket Magnetic Seal Loose', 'REFRIGERATOR', 'SYMPTOM_DEFECT', 'द400'),
('फ्रिज के अंदर पानी भर गया', 'Fridge Ke Andar Paani', 'Internal Drain Trough Choked', 'REFRIGERATOR', 'SYMPTOM_DEFECT', 'फ400'),
('करंट लग रहा है छूने पर', 'Current Lag Raha Hai', 'Chassis Electrical Shock / Earthing Fault', 'REFRIGERATOR', 'SEVERITY', 'क400'),
('थर्मोस्टेट खराब है', 'Thermostat Kharab Hai', 'Thermostat Sensor Failure', 'REFRIGERATOR', 'PART_COMPONENT', 'थ400'),
('रिले ओएलपी टिक टिक कर रहा है', 'Relay OLP Tik Tik', 'PTC Starter Relay Clicking Overload', 'REFRIGERATOR', 'SYMPTOM_DEFECT', 'र400');

-- ============================================================================
-- 3. WASHING MACHINE (वाशिंग मशीन) HINDI VOCABULARY
-- ============================================================================
INSERT INTO hindi_lexical_ontology (hindi_term, transliteration, standard_english_equivalent, appliance_category, semantic_role, phonetic_soundex_token) VALUES
('वाशिंग मशीन', 'Washing Machine', 'Washing Machine', 'WASHING_MACHINE', 'APPLIANCE_NAME', 'व400'),
('ड्रम नहीं घूम रहा है', 'Drum Nahi Ghoom Raha', 'Drum Motor Not Spinning', 'WASHING_MACHINE', 'SYMPTOM_DEFECT', 'ड400'),
('पानी बाहर नहीं निकल रहा', 'Paani Bahar Nahi Nikal', 'Water Drain Failure Error (OE)', 'WASHING_MACHINE', 'SYMPTOM_DEFECT', 'प400'),
('मशीन बहुत हिल रही है', 'Machine Bahut Hil Rahi', 'Severe Vibration / Tub Shaking', 'WASHING_MACHINE', 'SYMPTOM_DEFECT', 'म400'),
('पानी अंदर नहीं आ रहा', 'Paani Andar Nahi Aa Raha', 'Inlet Valve Blocked Error (4E)', 'WASHING_MACHINE', 'SYMPTOM_DEFECT', 'प400'),
('दरवाजा नहीं खुल रहा है', 'Darwaza Nahi Khul Raha', 'Door Lock Solenoid Stuck (dE)', 'WASHING_MACHINE', 'SYMPTOM_DEFECT', 'द400'),
('कपड़े गंदे रह जाते हैं', 'Kapde Gande Rah Jaate', 'Poor Wash Agitation Quality', 'WASHING_MACHINE', 'SYMPTOM_DEFECT', 'क400'),
('ड्रेन पंप', 'Drain Pump', 'Drain Pump Assembly', 'WASHING_MACHINE', 'PART_COMPONENT', 'ड400'),
('बेयरिंग में से आवाज आ रही है', 'Bearing Mein Se Aawaz', 'Tub Bearing Overhaul Needed', 'WASHING_MACHINE', 'SYMPTOM_DEFECT', 'ब400');

-- ============================================================================
-- 4. RO WATER PURIFIER (आरओ वाटर प्यूरीफायर) HINDI VOCABULARY
-- ============================================================================
INSERT INTO hindi_lexical_ontology (hindi_term, transliteration, standard_english_equivalent, appliance_category, semantic_role, phonetic_soundex_token) VALUES
('आरओ वाटर प्यूरीफायर', 'RO Purifier', 'RO Water Purifier', 'RO_PURIFIER', 'APPLIANCE_NAME', 'आ400'),
('पानी का स्वाद कड़वा है', 'Paani Ka Swad Kadwa', 'TDS High / Bitter Water Taste', 'RO_PURIFIER', 'SYMPTOM_DEFECT', 'प400'),
('पानी बहुत धीरे आ रहा है', 'Paani Bahut Dheere', 'Low Pure Water Discharge Flow', 'RO_PURIFIER', 'SYMPTOM_DEFECT', 'प400'),
('मोटर चल रही है पानी नहीं आ रहा', 'Motor Chal Rahi Hai', 'Pump Running But Tank Empty', 'RO_PURIFIER', 'SYMPTOM_DEFECT', 'म400'),
('वेस्ट वाटर लगातार बह रहा है', 'Waste Water Lagaataar', 'Solenoid Valve Leaking Reject Water', 'RO_PURIFIER', 'SYMPTOM_DEFECT', 'व400'),
('सारे फिल्टर बदलने हैं', 'Saare Filter Badalne', 'Full Filter Cartridge Replacement', 'RO_PURIFIER', 'ACTION_INTENT', 'స400'),
('मेम्ब्रेन चोक हो गई है', 'Membrane Choke Ho Gayi', 'RO Membrane Hard Water Scaling', 'RO_PURIFIER', 'SYMPTOM_DEFECT', 'म400');

-- ============================================================================
-- 5. TELEVISION & MICROWAVE (टीवी और माइक्रोवेव) HINDI VOCABULARY
-- ============================================================================
INSERT INTO hindi_lexical_ontology (hindi_term, transliteration, standard_english_equivalent, appliance_category, semantic_role, phonetic_soundex_token) VALUES
('टीवी', 'TV', 'Television', 'TELEVISION', 'APPLIANCE_NAME', 'ट400'),
('आवाज आ रही है पर चित्र नहीं', 'Aawaz Aa Rahi Hai Picture', 'Audio Present But Screen Blank', 'TELEVISION', 'SYMPTOM_DEFECT', 'आ400'),
('स्क्रीन पर रंगीन लाइनें आ गई', 'Screen Par Rangeen Line', 'T-Con Board / Ribbon Cable Lines', 'TELEVISION', 'SYMPTOM_DEFECT', 'स400'),
('एलईडी बैकलाइट खराब है', 'LED Backlight Kharab', 'Backlight Strip Replacement Needed', 'TELEVISION', 'PART_COMPONENT', 'ए400'),
('माइक्रोवेव', 'Microwave', 'Microwave Oven', 'MICROWAVE', 'APPLIANCE_NAME', 'म400'),
('घूम रहा है पर गर्म नहीं कर रहा', 'Ghoom Raha Par Garam Nahi', 'Turntable Spins But No Microwave Heat', 'MICROWAVE', 'SYMPTOM_DEFECT', 'घ400'),
('अंदर चिंगारी निकल रही है', 'Andar Chingari Nikal Rahi', 'High Voltage Arcing Sparks', 'MICROWAVE', 'SEVERITY', 'अ400');

-- Total Hindi Lexical entries: 40 granular entries with phonetics
