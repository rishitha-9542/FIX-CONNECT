"""
FIXCONNECT - Multilingual Corpus & Glossaries (English, Telugu, Hindi)
Provides offline, local translations of device categories, problem titles,
symptoms, root causes, DIY guidance, and UI terminology.
Strictly local: ZERO external translation APIs.
"""

# -------------------------------------------------------------
# 1. Device Category Names in English, Telugu, Hindi
# -------------------------------------------------------------
DEVICE_TRANSLATIONS = {
    'Washing Machine': {
        'en': 'Washing Machine',
        'te': 'వాషింగ్ మెషిన్',
        'hi': 'वॉशिंग मशीन'
    },
    'Refrigerator': {
        'en': 'Refrigerator',
        'te': 'రిఫ్రిజిరేటర్ (ఫ్రిజ్)',
        'hi': 'रेफ्रिजरेटर (फ्रिज)'
    },
    'Air Conditioner': {
        'en': 'Air Conditioner',
        'te': 'ఎయిర్ కండీషనర్ (ఏసీ)',
        'hi': 'एयर कंडीशनर (एसी)'
    },
    'Television': {
        'en': 'Television',
        'te': 'టెలివిజన్ (టీవీ)',
        'hi': 'टेलीविज़न (टीवी)'
    },
    'Microwave Oven': {
        'en': 'Microwave Oven',
        'te': 'మైక్రోవేవ్ ఓవెన్',
        'hi': 'माइक्रोवेव ओवन'
    },
    'Laptop': {
        'en': 'Laptop',
        'te': 'ల్యాప్‌టాప్',
        'hi': 'लैपटॉप'
    },
    'Desktop Computer': {
        'en': 'Desktop Computer',
        'te': 'డెస్క్‌టాప్ కంప్యూటర్',
        'hi': 'डेस्कटॉप कंप्यूटर'
    },
    'Mobile Phone': {
        'en': 'Mobile Phone',
        'te': 'మొబైల్ ఫోన్',
        'hi': 'मोबाइल फ़ोन'
    },
    'Printer & Scanner': {
        'en': 'Printer & Scanner',
        'te': 'ప్రింటర్ మరియు స్కానర్',
        'hi': 'प्रिंटर और स्कैनर'
    },
    'Water Purifier & Geyser': {
        'en': 'Water Purifier & Geyser',
        'te': 'వాటర్ ప్యూరిఫైయర్ & గీజర్',
        'hi': 'वाटर प्यूरीफायर और गीजर'
    }
}

# -------------------------------------------------------------
# 2. Problem Names in English, Telugu, Hindi
# -------------------------------------------------------------
PROBLEM_TRANSLATIONS = {
    'Water Inlet Problem': {
        'en': 'Water Inlet Problem',
        'te': 'నీటి ప్రవాహ సమస్య (వాటర్ రావడం లేదు)',
        'hi': 'पानी आने की समस्या (पानी नहीं आ रहा)'
    },
    'Drainage Blockage': {
        'en': 'Drainage Blockage',
        'te': 'నీరు బయటకు వెళ్లడం లేదు (డ్రైనేజ్ బ్లాక్)',
        'hi': 'पानी निकासी में रुकावट (ड्रेनेज ब्लॉक)'
    },
    'Spin & Vibration Noise': {
        'en': 'Spin & Vibration Noise',
        'te': 'స్పిన్ సమయంలో అధిక శబ్దం మరియు వైబ్రేషన్',
        'hi': 'स्पिन के समय तेज आवाज और कंपन'
    },
    'Drum Not Rotating': {
        'en': 'Drum Not Rotating',
        'te': 'డ్రమ్ తిరగడం లేదు',
        'hi': 'ड्रम नहीं घूम रहा है'
    },
    'Power / Machine Not Turning On': {
        'en': 'Power / Machine Not Turning On',
        'te': 'పవర్ రావడం లేదు / మెషిన్ ఆన్ కావడం లేదు',
        'hi': 'पावर नहीं आ रही / मशीन चालू नहीं हो रही'
    },
    'Door Lock / Latch Error': {
        'en': 'Door Lock / Latch Error',
        'te': 'డోర్ లాక్ / లాచ్ లోపం',
        'hi': 'दरवाजा लॉक / लैच खराबी'
    },
    'Water Leaking From Bottom': {
        'en': 'Water Leaking From Bottom',
        'te': 'క్రింది భాగం నుండి నీరు లీక్ అవుతోంది',
        'hi': 'निचले हिस्से से पानी का रिसाव'
    },
    'Program / PCB Error Code': {
        'en': 'Program / PCB Error Code',
        'te': 'డిస్ప్లేలో ఎర్రర్ కోడ్ / సర్క్యూట్ బోర్డ్ సమస్య',
        'hi': 'स्क्रीन पर एरर कोड / पीसीबी की समस्या'
    },

    'No Cooling / Warm Cabin': {
        'en': 'No Cooling / Warm Cabin',
        'te': 'ఫ్రిజ్ కూలింగ్ చేయడం లేదు / చల్లదనం లేదు',
        'hi': 'फ्रिज ठंडा नहीं कर रहा है / कूलिंग नहीं हो रही'
    },
    'Compressor Continuous Running': {
        'en': 'Compressor Continuous Running',
        'te': 'కంప్రెసర్ ఆగకుండా నిరంతరం నడుస్తోంది',
        'hi': 'कंप्रेसर बिना रुके लगातार चल रहा है'
    },
    'Excessive Frost & Ice Buildup': {
        'en': 'Excessive Frost & Ice Buildup',
        'te': 'డీప్‌ఫ్రీజర్‌లో అధికంగా మంచు గడ్డకట్టడం',
        'hi': 'फ्रीजर में बहुत ज्यादा बर्फ जमना'
    },
    'Water Leaking Inside Fridge': {
        'en': 'Water Leaking Inside Fridge',
        'te': 'ఫ్రిజ్ లోపల నీరు లీక్ అవుతోంది',
        'hi': 'फ्रिज के अंदर पानी जमा होना'
    },
    'Strange Humming / Clicking Noise': {
        'en': 'Strange Humming / Clicking Noise',
        'te': 'ఫ్రిజ్ నుండి వింత శబ్దం లేదా క్లిక్ సౌండ్',
        'hi': 'फ्रिज से अजीब आवाज या टिक-टिक की आवाज'
    },
    'Fridge Freezing Everything': {
        'en': 'Fridge Freezing Everything',
        'te': 'కూరగాయలు మరియు పాలు కూడా గడ్డకట్టడం',
        'hi': 'सब्जियां और सारा सामान जम जाना'
    },
    'Power Failure / Dead Refrigerator': {
        'en': 'Power Failure / Dead Refrigerator',
        'te': 'ఫ్రిజ్ పూర్తిగా ఆఫ్ అయింది / పవర్ లేదు',
        'hi': 'फ्रिज पूरी तरह बंद है / पावर नहीं आ रही'
    },
    'Door Gasket / Seal Issue': {
        'en': 'Door Gasket / Seal Issue',
        'te': 'డోర్ రబ్బర్ సీల్ సరిగ్గా మూతపడటం లేదు',
        'hi': 'दरवाजे की रबर सील ठीक से बंद नहीं हो रही'
    },

    'AC Not Cooling / Warm Air': {
        'en': 'AC Not Cooling / Warm Air',
        'te': 'ఏసీ చల్లని గాలి ఇవ్వడం లేదు / వేడి గాలి వస్తోంది',
        'hi': 'एसी ठंडा नहीं कर रहा / गर्म हवा दे रहा है'
    },
    'Water Dripping / Indoor Leaking': {
        'en': 'Water Dripping / Indoor Leaking',
        'te': 'గది లోపల ఏసీ నుండి నీరు కారుతోంది',
        'hi': 'कमरे के अंदर एसी से पानी टपक रहा है'
    },
    'Foul Odor / Stinky Airflow': {
        'en': 'Foul Odor / Stinky Airflow',
        'te': 'ఏసీ నుండి దుర్వాసన వస్తోంది',
        'hi': 'एसी से बदबू आ रही है'
    },
    'Outdoor Fan / Compressor Not Starting': {
        'en': 'Outdoor Fan / Compressor Not Starting',
        'te': 'అవుట్‌డోర్ యూనిట్ లేదా కంప్రెసర్ స్టార్ట్ కావడం లేదు',
        'hi': 'आउटडोर यूनिट या कंप्रेसर चालू नहीं हो रहा'
    },
    'Remote Control / Sensor Not Responding': {
        'en': 'Remote Control / Sensor Not Responding',
        'te': 'ఏసీ రిమోట్ పని చేయడం లేదు',
        'hi': 'एसी का रिमोट काम नहीं कर रहा है'
    },
    'High Power Tripping / MCB Trip': {
        'en': 'High Power Tripping / MCB Trip',
        'te': 'ఏసీ ఆన్ చేయగానే కరెంట్ ఎంసీబీ ట్రిప్ అవుతోంది',
        'hi': 'एसी चालू करते ही एमसीबी ट्रिप हो रही है'
    },
    'Loud Rattling / Vibration Noise': {
        'en': 'Loud Rattling / Vibration Noise',
        'te': 'ఏసీ నుండి పెద్దగా గిలకల శబ్దం వస్తోంది',
        'hi': 'एसी से खड़खड़ाहट की तेज आवाज आ रही है'
    },
    'Ice Formation on Evaporator Coils': {
        'en': 'Ice Formation on Evaporator Coils',
        'te': 'ఏసీ పైపులపై మంచు పేరుకుపోయింది',
        'hi': 'एसी के कॉइल पर बर्फ जम गई है'
    },

    'Black Screen With Audio Working': {
        'en': 'Black Screen With Audio Working',
        'te': 'టీవీలో సౌండ్ వస్తోంది కానీ స్క్రీన్ బ్లాక్‌గా ఉంది',
        'hi': 'टीवी में आवाज आ रही है लेकिन स्क्रीन काली है'
    },
    'No Power / Standby Red Light Only': {
        'en': 'No Power / Standby Red Light Only',
        'te': 'టీవీ ఆన్ కావడం లేదు / ఎరుపు లైట్ మాత్రమే వెలుగుతోంది',
        'hi': 'टीवी ऑन नहीं हो रहा / सिर्फ लाल बत्ती जल रही है'
    },
    'Horizontal / Vertical Lines on Panel': {
        'en': 'Horizontal / Vertical Lines on Panel',
        'te': 'టీవీ స్క్రీన్‌పై రంగు గీతలు కనిపిస్తున్నాయి',
        'hi': 'टीवी स्क्रीन पर धारियां/लाइनें आ रही हैं'
    },
    'Distorted Picture / Color Ghosting': {
        'en': 'Distorted Picture / Color Ghosting',
        'te': 'పిక్చర్ కలర్స్ మారిపోయాయి లేదా బ్లర్ అయింది',
        'hi': 'तस्वीर का रंग खराब होना या धुंधला दिखना'
    },
    'Audio / Speaker Crackling or Mute': {
        'en': 'Audio / Speaker Crackling or Mute',
        'te': 'టీవీ స్పీకర్లలో కిర్రుమనే శబ్దం లేదా సౌండ్ రావడం లేదు',
        'hi': 'स्पीकर में घरघराहट की आवाज या म्यूट होना'
    },
    'HDMI / Port No Signal Input': {
        'en': 'HDMI / Port No Signal Input',
        'te': 'హెచ్‌డీఎంఐ పోర్ట్ సిగ్నల్ రావడం లేదు (నో సిగ్నల్)',
        'hi': 'एचडीएमआई पोर्ट पर नो सिग्नल दिखा रहा है'
    },
    'Smart TV Bootloop / WiFi Drop': {
        'en': 'Smart TV Bootloop / WiFi Drop',
        'te': 'టీవీ లోగో వద్దే ఆగిపోతోంది లేదా వైఫై డిస్‌కనెక్ట్ అవుతోంది',
        'hi': 'स्मार्ट टीवी बार-बार रीस्टार्ट होना या वाईफाई ना पकड़ना'
    },
    'Cracked Panel / Glass Damage': {
        'en': 'Cracked Panel / Glass Damage',
        'te': 'టీవీ గ్లాస్ పగిలిపోయింది',
        'hi': 'टीवी स्क्रीन का शीशा टूट गया है'
    },

    'Microwave Runs But Not Heating': {
        'en': 'Microwave Runs But Not Heating',
        'te': 'మైక్రోవేవ్ తిరుగుతోంది కానీ ఆహారం వేడెక్కడం లేదు',
        'hi': 'माइक्रोवेव चल रहा है पर खाना गर्म नहीं हो रहा'
    },
    'Sparking / Arcing Inside Cavity': {
        'en': 'Sparking / Arcing Inside Cavity',
        'te': 'మైక్రోవేవ్ లోపల మంటలు లేదా స్పార్క్స్ వస్తున్నాయి',
        'hi': 'माइक्रोवेव के अंदर चिंगारी निकल रही है'
    },
    'Turntable Plate Not Rotating': {
        'en': 'Turntable Plate Not Rotating',
        'te': 'మైక్రోవేవ్ గ్లాస్ ప్లేట్ తిరగడం లేదు',
        'hi': 'माइक्रोवेव की कांच की प्लेट नहीं घूम रही'
    },
    'Touchpad / Keypad Not Responding': {
        'en': 'Touchpad / Keypad Not Responding',
        'te': 'బటన్లు లేదా టచ్ ప్యాడ్ పని చేయడం లేదు',
        'hi': 'टचपैड या बटन काम नहीं कर रहे हैं'
    },
    'Exhaust Fan / Internal Light Blown': {
        'en': 'Exhaust Fan / Internal Light Blown',
        'te': 'మైక్రోవేవ్ లోపల బల్బ్ వెలగడం లేదు',
        'hi': 'अंदर की लाइट नहीं जल रही है'
    },
    'Burning Smell or Smoke Emission': {
        'en': 'Burning Smell or Smoke Emission',
        'te': 'మైక్రోవేవ్ నుండి కాలుతున్న వాసన లేదా పొగ వస్తోంది',
        'hi': 'माइक्रोवेव से जलने की गंध या धुआं निकलना'
    },
    'Loud Humming / Buzzer Noise': {
        'en': 'Loud Humming / Buzzer Noise',
        'te': 'మైక్రోవేవ్ నుండి పెద్ద బజ్జింగ్ శబ్దం వస్తోంది',
        'hi': 'माइक्रोवेव से बहुत तेज भनभनाहट की आवाज'
    },
    'Door Latch / Switch Interlock Failure': {
        'en': 'Door Latch / Switch Interlock Failure',
        'te': 'మైక్రోవేవ్ డోర్ సరిగ్గా లాక్ కావడం లేదు',
        'hi': 'माइक्रोवेव का दरवाजा ठीक से बंद नहीं हो रहा'
    },

    'Laptop Not Powering On / Dead': {
        'en': 'Laptop Not Powering On / Dead',
        'te': 'ల్యాప్‌టాప్ ఆన్ కావడం లేదు / పూర్తిగా ఆఫ్ అయింది',
        'hi': 'लैपटॉप ऑन नहीं हो रहा / डेड हो गया है'
    },
    'Battery Not Charging / Draining Fast': {
        'en': 'Battery Not Charging / Draining Fast',
        'te': 'బ్యాటరీ చార్జ్ కావడం లేదు లేదా త్వరగా అయిపోతోంది',
        'hi': 'बैटरी चार्ज नहीं हो रही या बहुत जल्दी खत्म हो रही है'
    },
    'Screen Flickering / Dim Display': {
        'en': 'Screen Flickering / Dim Display',
        'te': 'ల్యాప్‌టాప్ స్క్రీన్ మెరుస్తోంది లేదా వెలుతురు తగ్గింది',
        'hi': 'स्क्रीन झिलमिला रही है या डिस्प्ले बहुत धीमा है'
    },
    'Overheating & Sudden Shutdown': {
        'en': 'Overheating & Sudden Shutdown',
        'te': 'ల్యాప్‌టాప్ విపరీతంగా వేడెక్కి ఆటోమేటిక్‌గా ఆగిపోతోంది',
        'hi': 'लैपटॉप बहुत गर्म होकर अपने आप बंद हो रहा है'
    },
    'Keyboard Keys Not Working': {
        'en': 'Keyboard Keys Not Working',
        'te': 'ల్యాప్‌టాప్ కీబోర్డ్ కీలు పని చేయడం లేదు',
        'hi': 'लैपटॉप कीबोर्ड के बटन काम नहीं कर रहे हैं'
    },
    'Blue Screen of Death / OS Crash': {
        'en': 'Blue Screen of Death / OS Crash',
        'te': 'బ్లూ స్క్రీన్ ఎర్రర్ వస్తోంది (BSOD)',
        'hi': 'ब्लू स्क्रीन एरर आ रही है / ओएस क्रैश'
    },
    'Trackpad / Cursor Jumping': {
        'en': 'Trackpad / Cursor Jumping',
        'te': 'మౌస్ కర్సర్ పిచ్చిపిచ్చిగా ఎగురుతోంది',
        'hi': 'माउस कर्सर अपने आप कूद रहा है'
    },
    'Liquid Spill / Sticky Chassis': {
        'en': 'Liquid Spill / Sticky Chassis',
        'te': 'ల్యాప్‌టాప్‌పై నీరు లేదా టీ పడింది',
        'hi': 'लैपटॉप पर पानी या चाय गिर गई है'
    },

    'Desktop No Display / Beep Codes': {
        'en': 'Desktop No Display / Beep Codes',
        'te': 'కంప్యూటర్‌లో డిస్ప్లే రావడం లేదు లేదా బీప్ శబ్దాలు వస్తున్నాయి',
        'hi': 'कंप्यूटर चालू है पर डिस्प्ले नहीं आ रहा या बीप की आवाज'
    },
    'Power Supply Unit / SMPS Blown': {
        'en': 'Power Supply Unit / SMPS Blown',
        'te': 'కంప్యూటర్ పవర్ సప్లై (SMPS) కాలిపోయింది',
        'hi': 'कंप्यूटर का एसएमपीएस खराब हो गया है'
    },
    'Frequent Freezing / CPU Overheat': {
        'en': 'Frequent Freezing / CPU Overheat',
        'te': 'కంప్యూటర్ మాటిమాటికీ హ్యాంగ్ అవుతోంది',
        'hi': 'कंप्यूटर बार-बार हैंग हो रहा है'
    },
    'Hard Drive Clicking / Disk Read Error': {
        'en': 'Hard Drive Clicking / Disk Read Error',
        'te': 'హార్డ్ డిస్క్ నుండి క్లిక్ శబ్దాలు వస్తున్నాయి',
        'hi': 'हार्ड डिस्क से टिक-टिक की आवाज आ रही है'
    },
    'RAM / Memory Fault Detection': {
        'en': 'RAM / Memory Fault Detection',
        'te': 'ర్యామ్ మెమొరీ లోపం',
        'hi': 'रैम मेमोरी की खराबी'
    },
    'GPU / Graphics Card Artifacts': {
        'en': 'GPU / Graphics Card Artifacts',
        'te': 'గ్రాఫిక్స్ కార్డ్ లోపం వల్ల స్క్రీన్‌పై రంగు చుక్కలు',
        'hi': 'ग्राफिक्स कार्ड में गड़बड़ी से स्क्रीन पर धब्बे'
    },
    'USB / Audio Front Ports Dead': {
        'en': 'USB / Audio Front Ports Dead',
        'te': 'ముందు వైపు USB పోర్టులు పని చేయడం లేదు',
        'hi': 'आगे के यूएसबी पोर्ट काम नहीं कर रहे'
    },
    'System Boot Failure / No OS Found': {
        'en': 'System Boot Failure / No OS Found',
        'te': 'విండోస్ బూట్ కావడం లేదు (ఆపరేటింగ్ సిస్టమ్ దొరకలేదు)',
        'hi': 'विंडोज लोड नहीं हो रही (ऑपरेटिंग सिस्टम नहीं मिला)'
    },

    'Display Cracked / Touch Unresponsive': {
        'en': 'Display Cracked / Touch Unresponsive',
        'te': 'మొబైల్ డిస్ప్లే పగిలిపోయింది / టచ్ స్పందించడం లేదు',
        'hi': 'मोबाइल स्क्रीन टूट गई / टच काम नहीं कर रहा'
    },
    'Battery Swollen / Fast Discharging': {
        'en': 'Battery Swollen / Fast Discharging',
        'te': 'ఫోన్ బ్యాటరీ ఉబ్బింది / వేగంగా తగ్గిపోతోంది',
        'hi': 'फोन की बैटरी फूल गई है / तेजी से उतर रही है'
    },
    'Charging Port Loose / Moisture Error': {
        'en': 'Charging Port Loose / Moisture Error',
        'te': 'చార్జింగ్ పిన్ లూజ్ అయింది లేదా తేమ ఉందని చూపిస్తోంది',
        'hi': 'चार्जिंग पोर्ट ढीला है या नमी की चेतावनी दिखा रहा है'
    },
    'Speaker / Microphone Muffled': {
        'en': 'Speaker / Microphone Muffled',
        'te': 'ఫోన్ మాట్లాడేటప్పుడు గొంతు స్పష్టంగా వినపడటం లేదు',
        'hi': 'बात करते समय आवाज साफ नहीं आ रही'
    },
    'Water Damage / Submerged Phone': {
        'en': 'Water Damage / Submerged Phone',
        'te': 'ఫోన్ నీళ్లలో పడిపోయింది',
        'hi': 'फोन पानी में गिर गया है'
    },
    'Phone Stuck on Boot Logo': {
        'en': 'Phone Stuck on Boot Logo',
        'te': 'ఫోన్ ఆన్ చేసినప్పుడు కంపెనీ లోగో దగ్గరే ఆగిపోతోంది',
        'hi': 'फोन कंपनी के लोगो पर ही अटका हुआ है'
    },
    'Camera Blurry / Focus Shaking': {
        'en': 'Camera Blurry / Focus Shaking',
        'te': 'మొబైల్ కెమెరా మసకగా ఉంది లేదా ఊగుతోంది',
        'hi': 'कैमरा धुंधला आ रहा है या हिल रहा है'
    },
    'Network / SIM Card Not Detected': {
        'en': 'Network / SIM Card Not Detected',
        'te': 'సిమ్ కార్డు లేదా నెట్‌వర్క్ సిగ్నల్ రావడం లేదు',
        'hi': 'सिम कार्ड नहीं पकड़ रहा या नेटवर्क नहीं है'
    },

    'Paper Jam in Roller Feed': {
        'en': 'Paper Jam in Roller Feed',
        'te': 'ప్రింటర్‌లో పేపర్ ఇరుక్కుపోయింది (పేపర్ జామ్)',
        'hi': 'प्रिंटर में कागज फंस गया है (पेपर जैम)'
    },
    'Faded / Streaky / Blank Page Print': {
        'en': 'Faded / Streaky / Blank Page Print',
        'te': 'ప్రింటింగ్ మసకగా వస్తోంది లేదా తెల్ల పేపర్ వస్తోంది',
        'hi': 'प्रिंट बहुत हल्का आ रहा है या सादा कागज निकल रहा है'
    },
    'Cartridge / Toner Not Recognized': {
        'en': 'Cartridge / Toner Not Recognized',
        'te': 'ఇంక్ కార్ట్రిడ్జ్ లేదా టోనర్ గుర్తించబడటం లేదు',
        'hi': 'इंक कार्ट्रिज या टोनर नहीं पहचान रहा'
    },
    'Printer Offline / WiFi Connection Dropped': {
        'en': 'Printer Offline / WiFi Connection Dropped',
        'te': 'ప్రింటర్ ఆఫ్‌లైన్ అని చూపిస్తోంది',
        'hi': 'प्रिंटर ऑफलाइन दिखा रहा है / वाईफाई कनेक्शन कटा'
    },
    'Scanner Carriage Stuck / Grinding Sound': {
        'en': 'Scanner Carriage Stuck / Grinding Sound',
        'te': 'స్కానర్ గ్లాస్ కదలడం లేదు లేదా కిర్రుమనే శబ్దం',
        'hi': 'स्कैनर अटक गया है या घिसने की आवाज आ रही है'
    },
    'Ink Absorber Pad Full / Error 5B00': {
        'en': 'Ink Absorber Pad Full / Error 5B00',
        'te': 'ఇంక్ వేస్ట్ ప్యాడ్ నిండిపోయింది (ఎర్రర్ 5B00)',
        'hi': 'इंक पैड भर गया है (एरर 5B00)'
    },
    'Paper Feed Double Grabbing': {
        'en': 'Paper Feed Double Grabbing',
        'te': 'ఒకేసారి 2-3 పేపర్లు లోపలికి లాక్కుంటోంది',
        'hi': 'प्रिंटर एक साथ कई कागज खींच रहा है'
    },
    'Continuous Roller Whining Noise': {
        'en': 'Continuous Roller Whining Noise',
        'te': 'రోలర్ నుండి విపరీతమైన కీచు శబ్దం వస్తోంది',
        'hi': 'रोलर से लगातार चरमराहट की आवाज'
    },

    'RO Water Not Flowing / Tank Empty': {
        'en': 'RO Water Not Flowing / Tank Empty',
        'te': 'వాటర్ ప్యూరిఫైయర్ నుండి నీరు రావడం లేదు / ట్యాంక్ ఖాళీగా ఉంది',
        'hi': 'आरो से पानी नहीं आ रहा / टंकी खाली है'
    },
    'Geyser Not Heating Water': {
        'en': 'Geyser Not Heating Water',
        'te': 'గీజర్ నీటిని వేడి చేయడం లేదు',
        'hi': 'गीजर पानी गर्म नहीं कर रहा है'
    },
    'Water Leaking From Tank / Piping': {
        'en': 'Water Leaking From Tank / Piping',
        'te': 'గీజర్ లేదా ఫిల్టర్ పైపుల నుండి నీరు కారుతోంది',
        'hi': 'गीजर या पाइप से पानी टपक रहा है'
    },
    'Continuous Beeping / Filter Expired Light': {
        'en': 'Continuous Beeping / Filter Expired Light',
        'te': 'ప్యూరిఫైయర్ నిరంతరం బీప్ సౌండ్ చేస్తోంది / ఫిల్టర్ మార్చాలి',
        'hi': 'प्यूरीफायर लगातार बीप कर रहा है / फिल्टर बदलने की लाइट'
    },
    'TDS High / Saline Taste in Drinking Water': {
        'en': 'TDS High / Saline Taste in Drinking Water',
        'te': 'తాగునీరు ఉప్పగా ఉంది / టీడీఎస్ ఎక్కువగా ఉంది',
        'hi': 'पीने का पानी खारा लग रहा है / टीडीएस ज्यादा है'
    },
    'Geyser Thermostat Overheating / Steam Blowing': {
        'en': 'Geyser Thermostat Overheating / Steam Blowing',
        'te': 'గీజర్ నుండి ఆవిరి మరియు విపరీతమైన వేడి నీరు వస్తోంది',
        'hi': 'गीजर से भाप और बहुत ज्यादा खौलता पानी निकलना'
    },
    'Booster Pump Vibration / High Pressure Leak': {
        'en': 'Booster Pump Vibration / High Pressure Leak',
        'te': 'బూస్టర్ మోటార్ తీవ్రంగా కంపిస్తోంది',
        'hi': 'बूस्टर मोटर बहुत ज्यादा कांप रही है'
    },
    'Electric Shock / Earthing Leakage on Tap': {
        'en': 'Electric Shock / Earthing Leakage on Tap',
        'te': 'నల్లా పట్టుకుంటే విద్యుత్ షాక్ కొడుతోంది (ఎర్తింగ్ సమస్య)',
        'hi': 'नल छूने पर बिजली का झटका लग रहा है (अर्थिंग समस्या)'
    }
}

# -------------------------------------------------------------
# 3. Severity Level Translations
# -------------------------------------------------------------
SEVERITY_TRANSLATIONS = {
    'LOW': {
        'en': 'Low Severity',
        'te': 'తక్కువ తీవ్రత (సాధారణ సమస్య)',
        'hi': 'कम गंभीरता (साधारण समस्या)'
    },
    'MEDIUM': {
        'en': 'Medium Severity',
        'te': 'మధ్యస్థ తీవ్రత (శ్రద్ధ అవసరం)',
        'hi': 'मध्यम गंभीरता (ध्यान देने योग्य)'
    },
    'HIGH': {
        'en': 'High Severity',
        'te': 'అధిక తీవ్రత (త్వరిత మరమ్మతు అవసరం)',
        'hi': 'उच्च गंभीरता (जल्द मरम्मत जरूरी)'
    },
    'CRITICAL': {
        'en': 'Critical Emergency',
        'te': 'అత్యవసర ప్రమాద హెచ్చరిక (వెంటనే ఆపండి)',
        'hi': 'गंभीर आपातकाल (तुरंत बंद करें)'
    }
}

# -------------------------------------------------------------
# 4. Common UI Action Translations
# -------------------------------------------------------------
UI_ACTION_TRANSLATIONS = {
    'technician_recommended': {
        'en': 'Technician inspection recommended.',
        'te': 'టెక్నీషియన్ ప్రత్యక్ష తనిఖీ సిఫార్సు చేయబడింది.',
        'hi': 'तकनीशियन द्वारा जांच की सिफारिश की जाती है।'
    },
    'confidence_low_warning': {
        'en': 'AI confidence is low. Technician inspection recommended.',
        'te': 'ఏఐ ఖచ్చితత్వం తక్కువగా ఉంది. టెక్నీషియన్ తనిఖీ సిఫార్సు చేయబడింది.',
        'hi': 'एआई का आत्मविश्वास कम है। तकनीशियन द्वारा जांच की सिफारिश की जाती है।'
    },
    'find_technician': {
        'en': 'Find Technician',
        'te': 'టెక్నీషియన్ను కనుగొనండి',
        'hi': 'तकनीशियन खोजें'
    },
    'book_technician': {
        'en': 'Book Technician (₹0 Fee)',
        'te': 'టెక్నీషియన్ను బుక్ చేయండి (₹0 రుసుము)',
        'hi': 'तकनीशियन बुक करें (₹0 शुल्क)'
    },
    'problem_solved_question': {
        'en': 'Did this safe check solve your problem?',
        'te': 'ఈ ప్రాథమిక పరిశీలనతో మీ సమస్య పరిష్కారమైందా?',
        'hi': 'क्या इस बुनियादी जांच से आपकी समस्या हल हो गई?'
    },
    'yes_solved': {
        'en': 'Yes, Solved!',
        'te': 'అవును, సమస్య పరిష్కారమైంది!',
        'hi': 'हाँ, हल हो गया!'
    },
    'no_need_technician': {
        'en': 'No, Still Not Solved (Find Technician)',
        'te': 'లేదు, ఇంకా పరిష్కారం కాలేదు (టెక్నీషియన్ కావాలి)',
        'hi': 'नहीं, अभी भी ठीक नहीं हुआ (तकनीशियन खोजें)'
    },
    'inspection_fee_note': {
        'en': 'Fixed Doorstep Inspection Fee: ₹199 (No booking fee)',
        'te': 'ఖచ్చితమైన ఇంటి వద్ద తనిఖీ రుసుము: ₹199 (బుకింగ్ రుసుము లేదు)',
        'hi': 'निश्चित डोरस्टेप निरीक्षण शुल्क: ₹199 (कोई बुकिंग शुल्क नहीं)'
    }
}
