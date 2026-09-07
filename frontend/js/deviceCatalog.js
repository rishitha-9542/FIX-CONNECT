/**
 * FIXCONNECT - Authoritative Device & Appliance Taxonomy Catalog
 * Enforces strict Category -> Brand -> Model cascading dependencies.
 * Zero external dependencies.
 */

(function (global) {
  'use strict';

  const DEVICE_CATALOG = {
    'Desktop PC': {
      id: 'computer',
      displayName: 'Desktop PC',
      icon: 'bi-display',
      defaultBrand: 'HP',
      defaultModel: 'Tower PC',
      sampleQueries: [
        { label: 'No Display Signal', text: 'PC powers ON, fans spin, but monitor screen shows No Signal.' },
        { label: 'Random Freezing', text: 'Desktop freezes randomly or crashes to blue screen under load.' },
        { label: 'SMPS / Power Issue', text: 'PC does not power ON at all, no lights or fan movement.' }
      ],
      brands: {
        'HP': [
          'Pavilion Desktop Tower',
          'OMEN Gaming Desktop',
          'HP Slim Desktop',
          'Envy All-in-One 32',
          'ProDesk 400 Microtower',
          'Z-Series Workstation',
          'HP All-in-One 24'
        ],
        'Dell': [
          'Inspiron Compact Desktop',
          'OptiPlex Micro / SFF Tower',
          'XPS Desktop Special Edition',
          'Alienware Aurora Gaming Rig',
          'Precision Fixed Workstation',
          'Inspiron 24 All-in-One'
        ],
        'Lenovo': [
          'IdeaCentre 5i Tower',
          'ThinkCentre M-Series Tiny / SFF',
          'Legion Tower Gaming PC',
          'Yoga AIO 7 All-in-One',
          'ThinkStation P-Series Workstation',
          'IdeaCentre AIO 3'
        ],
        'Apple iMac': [
          'iMac 24-inch (Apple Silicon M-Series)',
          'iMac 27-inch 5K Retina Display',
          'Mac mini (M-Series Desktop)',
          'Mac Studio Compact Workstation',
          'Mac Pro Tower Workstation'
        ],
        'Custom Build': [
          'Custom ATX Mid-Tower PC',
          'Custom Mini-ITX Compact Build',
          'Custom Water-Cooled Gaming Rig',
          'Deep Learning / AI Workstation',
          'Home Office Budget PC',
          'Full-Tower Content Creation Rig'
        ],
        'Asus': [
          'ROG Strix Gaming Desktop',
          'ExpertCenter D-Series Tower',
          'Zen AiO 24 All-in-One',
          'ProArt Station Workstation'
        ],
        'Acer': [
          'Aspire TC Desktop',
          'Predator Orion Gaming Rig',
          'Nitro 50 Gaming Desktop',
          'Veriton Business Desktop'
        ],
        'Other': [
          'Tower PC',
          'Mini PC',
          'All-in-One PC',
          'Workstation PC',
          'Gaming Rig',
          'Other Desktop Model'
        ]
      }
    },

    'Laptop': {
      id: 'laptop',
      displayName: 'Laptop',
      icon: 'bi-laptop',
      defaultBrand: 'Dell',
      defaultModel: 'Ultrabook',
      sampleQueries: [
        { label: 'Overheating & Shutting Down', text: 'Laptop gets very hot near exhaust vent and suddenly shuts down.' },
        { label: 'Screen Cracked / Blank', text: 'Laptop turns ON but screen is pitch black or has cracked lines.' },
        { label: 'Keyboard Not Responding', text: 'Several keyboard keys not responding or typing repeated characters.' }
      ],
      brands: {
        'Dell': [
          'XPS 13 / 15 Ultrabook',
          'Inspiron 15 Thin & Light',
          'Latitude Commercial Notebook',
          'Alienware m16 Gaming Laptop',
          'G15 Gaming Series',
          'Precision Mobile Workstation'
        ],
        'HP': [
          'Spectre x360 2-in-1',
          'Envy 14 / 16 Studio Notebook',
          'Pavilion 15 Everyday Laptop',
          'OMEN 16 Gaming Laptop',
          'Victus 15 Gaming Notebook',
          'EliteBook Business Laptop'
        ],
        'Lenovo': [
          'ThinkPad X1 Carbon',
          'ThinkPad T-Series Workhorse',
          'IdeaPad Slim 3 / 5',
          'Legion Pro 5 / 7 Gaming',
          'Yoga 7i Convertible 2-in-1',
          'LOQ Gaming Laptop'
        ],
        'Apple': [
          'MacBook Air 13-inch (M2/M3)',
          'MacBook Air 15-inch (M2/M3)',
          'MacBook Pro 14-inch (M-Pro/Max)',
          'MacBook Pro 16-inch (M-Pro/Max)',
          'MacBook Air 13-inch M1'
        ],
        'Asus': [
          'ZenBook 14 OLED Ultrabook',
          'ROG Zephyrus G14 / G16',
          'TUF Gaming A15 / F15',
          'VivoBook 15 Slim Notebook',
          'ROG Strix SCAR 16'
        ],
        'Acer': [
          'Swift Go 14 Ultrabook',
          'Aspire 5 Everyday Laptop',
          'Predator Helios 16 Gaming',
          'Nitro V 15 Gaming Laptop',
          'TravelMate Business Series'
        ],
        'MSI': [
          'Katana 15 Gaming Laptop',
          'Stealth 16 Studio',
          'Modern 14 Ultrabook',
          'Prestige 16 AI Evo',
          'Raider GE78 HX Gaming'
        ],
        'Other': [
          'Ultrabook',
          'Gaming Laptop',
          'Business Notebook',
          '2-in-1 Convertible',
          'Other Laptop Model'
        ]
      }
    },

    'Mobile & Tablet': {
      id: 'mobile',
      displayName: 'Mobile & Tablet',
      icon: 'bi-phone',
      defaultBrand: 'Apple',
      defaultModel: 'Flagship Smartphone',
      sampleQueries: [
        { label: 'Battery Draining Fast', text: 'Battery drains rapidly within 2 hours or phone shuts off at 30%.' },
        { label: 'Screen Display Damaged', text: 'Touchscreen glass cracked with lines and unresponsive touch.' },
        { label: 'Charging Port Loose', text: 'Charging cable does not connect properly and disconnects frequently.' }
      ],
      brands: {
        'Apple': [
          'iPhone 15 Pro / Pro Max',
          'iPhone 15 / 15 Plus',
          'iPhone 14 / 13 Standard',
          'iPad Pro 11 / 12.9 (M-Series)',
          'iPad Air (10.9-inch)',
          'iPad 10th Gen Standard',
          'iPad mini 6'
        ],
        'Samsung': [
          'Galaxy S24 / S24 Ultra Flagship',
          'Galaxy S23 / S23 FE',
          'Galaxy Z Fold 5 / Z Flip 5',
          'Galaxy A54 / A34 Midrange',
          'Galaxy Tab S9 / S9 Ultra',
          'Galaxy Tab A9+ Tablet'
        ],
        'OnePlus': [
          'OnePlus 12 / 12R Flagship',
          'OnePlus 11 / 10 Pro',
          'OnePlus Nord 3 / CE 3 Lite',
          'OnePlus Open Foldable',
          'OnePlus Pad Tablet'
        ],
        'Xiaomi': [
          'Xiaomi 14 / 13 Pro Flagship',
          'Redmi Note 13 / 13 Pro+',
          'Redmi 12 / 13C Budget',
          'Xiaomi Pad 6 Tablet',
          'POCO X6 Pro / F5'
        ],
        'Vivo': [
          'Vivo X100 / X90 Pro Flagship',
          'Vivo V29 / V30 Series',
          'Vivo T2 / T3 Pro 5G',
          'Vivo Y200 / Y28 Budget'
        ],
        'Oppo': [
          'Find N3 / N2 Flip Foldable',
          'Reno 11 / 10 Pro+ 5G',
          'Oppo F25 / F23 Pro',
          'Oppo Pad Air Tablet'
        ],
        'Realme': [
          'Realme 12 Pro+ / 12 Pro',
          'Realme GT 5 / GT Neo',
          'Realme Narzo 60 / 70 Pro',
          'Realme Pad 2 Tablet'
        ],
        'Other': [
          'Flagship Smartphone',
          'Mid-Range Smartphone',
          'Android Tablet',
          'iPad',
          'Budget Smartphone',
          'Other Mobile Device'
        ]
      }
    },

    'Microwave': {
      id: 'microwave',
      displayName: 'Microwave',
      icon: 'bi-box-seam',
      defaultBrand: 'LG',
      defaultModel: 'Convection Microwave',
      sampleQueries: [
        { label: 'Plate Turns But Not Heating', text: 'Microwave turntable spins and timer runs, but food stays completely cold.' },
        { label: 'Sparking / Burning Smell', text: 'Sparks and popping noise visible inside cavity when microwave starts.' },
        { label: 'Touchpad Dead', text: 'Buttons on keypad do not register when pressed or display error code.' }
      ],
      brands: {
        'LG': [
          'Charcoal Convection Microwave (32L)',
          'NeoChef Smart Inverter Solo (20L)',
          'Convection Microwave with Diet Fry (28L)',
          'Grill Microwave Oven (23L)'
        ],
        'IFB': [
          '30L Convection Microwave Oven',
          '25L Convection with Rotisserie',
          '20L Solo Compact Microwave',
          '23L Grill Microwave Oven'
        ],
        'Samsung': [
          'Baker Series Convection Microwave (28L)',
          'HotBlast Technology Convection (32L)',
          'Ceramic Enamel Solo Microwave (23L)',
          'SlimFry Multi-function Oven'
        ],
        'Bajaj': [
          '17L Solo Mechanical Microwave',
          '20L Grill Microwave Oven',
          '25L Convection Oven',
          'Majesty 16L Oven Toaster Grill (OTG)'
        ],
        'Panasonic': [
          '27L Convection Microwave (360 Auto Cook)',
          '23L Compact Convection Oven',
          '20L Solo Touchpad Microwave',
          'Inverter Flatbed Microwave (27L)'
        ],
        'Morphy Richards': [
          '24L Convection Microwave Oven',
          '20L Solo Microwave Oven',
          'Besto 29L OTG / Microwave',
          'Motorised Rotisserie Convection (30L)'
        ],
        'Other': [
          'Solo Microwave',
          'Grill Microwave',
          'Convection Microwave',
          'Built-in Oven',
          'Other Microwave Model'
        ]
      }
    },

    'Printer': {
      id: 'printer',
      displayName: 'Printer',
      icon: 'bi-printer',
      defaultBrand: 'HP',
      defaultModel: 'Ink Tank All-in-One',
      sampleQueries: [
        { label: 'Paper Jam & Roller Noise', text: 'Paper gets crumpled during feed and rollers make loud grinding sound.' },
        { label: 'Faded / Streaked Print', text: 'Printed pages have horizontal white stripes or faded text.' },
        { label: 'Offline / WiFi Error', text: 'Printer shows offline on laptop and fails to connect to WiFi router.' }
      ],
      brands: {
        'HP': [
          'Smart Tank 580 All-in-One WiFi',
          'LaserJet Pro MFP M126nw Monochrome',
          'Ink Tank 315 Color Printer',
          'DeskJet 2723 All-in-One',
          'LaserJet M1005 MFP Classic'
        ],
        'Canon': [
          'PIXMA MegaTank G3010 / G3020 WiFi',
          'imageCLASS MF3010 Laser Multifunction',
          'PIXMA E477 WiFi Color Inkjet',
          'imageCLASS LBP2900B Laser Printer',
          'MAXIFY GX6070 Business Inkjet'
        ],
        'Epson': [
          'EcoTank L3210 All-in-One Ink Tank',
          'EcoTank L3250 Wi-Fi Multi-Function',
          'EcoTank L6270 Duplex Business',
          'WorkForce Pro Heavy Duty',
          'EcoTank Monochrome M1120'
        ],
        'Brother': [
          'DCP-T520W Ink Tank Printer WiFi',
          'DCP-L2541DW Auto-Duplex Laser MFP',
          'HL-L2321D Monochrome Laser',
          'DCP-T820DW Commercial Tank',
          'MFC-T920DW Wireless Duplex'
        ],
        'Other': [
          'Ink Tank All-in-One',
          'Laser Monochrome Printer',
          'Color Laser Printer',
          'Photo Inkjet Printer',
          'Dot Matrix / POS Printer',
          'Other Printer Model'
        ]
      }
    },

    'Kitchen Appliances': {
      id: 'kitchen-appliances',
      displayName: 'Kitchen Appliances',
      icon: 'bi-cup-hot',
      defaultBrand: 'Prestige',
      defaultModel: 'Induction Cooktop',
      sampleQueries: [
        { label: 'Induction Cooktop E0 Error', text: 'Cooktop beeps with E0 error when pan is placed and stops heating.' },
        { label: 'Mixer Grinder Overload', text: 'Mixer motor trips red reset button underneath and smells like burning wire.' },
        { label: 'RO Water Purifier Leak', text: 'Water dripping continuously from membrane housing or purifier beeps.' }
      ],
      brands: {
        'Prestige': [
          'Induction Cooktop PIC 20.0 (1600W)',
          'Deluxe Total Touch Induction (2000W)',
          'Iris 750W Mixer Grinder (3 Jars)',
          'Electric Kettle PKOSS 1.5L',
          'Kitchen Chimney Oscar / Curved Glass'
        ],
        'Philips': [
          'Viva Collection HD4928 Induction Cooktop',
          'HL7756/00 750W Mixer Grinder',
          'Digital Airfryer HD9252',
          'Electric Citrus Juicer & Blender',
          'Viva Collection Food Processor'
        ],
        'Preethi': [
          'Zodiac MG 218 750W Mixer Grinder with Food Processor',
          'Blue Leaf Platinum 750W Mixer',
          'Crown 1800W Induction Cooktop',
          'Steamer & Electric Rice Cooker'
        ],
        'Kent': [
          'Kent Grand Plus RO+UV+UF+TDS Water Purifier',
          'Kent Pearl Mineral RO Water Purifier',
          'Kent Superb Copper RO Purifier',
          'Kent Induction Cooktop (1500W)',
          'Kent Cold Pressed Juicer'
        ],
        'Aquaguard': [
          'Aquaguard Marvel NXT RO+UV+MTDS Purifier',
          'Aquaguard Aura RO+UV+Copper+Zinc',
          'Aquaguard Enhance UV+UF Water Purifier',
          'Aquaguard Ritz Stainless Steel Tank RO'
        ],
        'Faber': [
          'Faber 60cm 1200 m3/h Filterless Auto-Clean Chimney',
          'Faber 90cm Curved Glass Hood',
          'Faber 3-Burner Toughened Glass Cooktop',
          'Faber Built-in Microwave & Oven Combo'
        ],
        'Bosch': [
          'TrueMixx Pro 1000W Mixer Grinder',
          'Bosch Series 4 Chimney Auto Clean',
          'Bosch Built-in Induction Hob',
          'Bosch Kitchen Machine Food Processor'
        ],
        'Other': [
          'Induction Cooktop',
          'Mixer Grinder',
          'RO Water Purifier',
          'Kitchen Chimney',
          'Food Processor',
          'Electric Kettle',
          'Other Kitchen Appliance'
        ]
      }
    },

    'Washing Machine': {
      id: 'washing-machine',
      displayName: 'Washing Machine',
      icon: 'bi-droplet-half',
      defaultBrand: 'Samsung',
      defaultModel: 'Front Load Fully Automatic',
      sampleQueries: [
        { label: 'Water Inlet Issue', text: 'Washing machine is ON but water is not coming inside.' },
        { label: 'Drainage Error', text: 'Water stays inside drum after wash cycle and machine beeps 5E error.' },
        { label: 'Excess Vibration / Noise', text: 'Drum makes loud banging and shaking violently during spin cycle.' }
      ],
      brands: {
        'Samsung': [
          'Front Load Fully Automatic (AI Ecobubble 7kg/8kg)',
          'Top Load Fully Automatic (Wobble Technology 6.5kg/7kg)',
          'Semi-Automatic Twin Tub (Air Turbo 7.5kg/8.5kg)',
          'Inverter Direct Drive Hygiene Steam',
          'Washer Dryer Combo (9kg/6kg)'
        ],
        'LG': [
          'Front Load Fully Automatic (AI DD 7kg/8kg/9kg)',
          'Top Load Smart Inverter (Turbodrum 6.5kg/7.5kg)',
          'Semi-Automatic Twin Tub (Roller Jet Pulsator 8kg)',
          'Direct Drive 6 Motion Inverter Front Load',
          'LG WashTower Dual Stack'
        ],
        'Whirlpool': [
          'Top Load Fully Automatic (360 BloomWash Pro 7.5kg)',
          'Front Load Fully Automatic (FreshCare 8kg)',
          'Semi-Automatic Superoak Twin Tub (8.5kg)',
          'WhiteMagic Elite Top Load (7kg)'
        ],
        'IFB': [
          'Front Load Fully Automatic (Senator / Elite Plus 7kg/8kg)',
          'Top Load Fully Automatic (TL-RDW Aqua 6.5kg/7kg)',
          'Inverter Front Load Steam Wash (8.5kg)',
          'Washer Dryer Executive Plus'
        ],
        'Bosch': [
          'Front Load Fully Automatic (Series 6 8kg AntiTangle)',
          'Front Load Series 4 7kg SpeedPerfect',
          'Top Load Serie 4 Smart Inverter 7.5kg',
          'Series 8 German Engineered Heavy Duty'
        ],
        'Godrej': [
          'Top Load Fully Automatic (Eon Allure 6.5kg/7kg)',
          'Semi-Automatic Edge Ultima Twin Tub (8kg)',
          'Front Load Inverter Direct Drive (7kg)'
        ],
        'Haier': [
          'Top Load Fully Automatic (Oceanus Wave 7.5kg)',
          'Front Load Super Drum (Direct Motion Motor 8kg)',
          'Semi-Automatic Twin Tub (Anti-Bacterial Vortex 8.5kg)'
        ],
        'Other': [
          'Front Load Fully Automatic',
          'Top Load Fully Automatic',
          'Semi-Automatic Twin Tub',
          'Inverter Direct Drive Model',
          'Washer Dryer Combo',
          'Other Washing Machine'
        ]
      }
    },

    'Refrigerator': {
      id: 'refrigerator',
      displayName: 'Refrigerator',
      icon: 'bi-snow',
      defaultBrand: 'LG',
      defaultModel: 'Double Door Frost Free',
      sampleQueries: [
        { label: 'Not Cooling Inside', text: 'Inside fridge is warm though light turns on and faint motor hum is heard.' },
        { label: 'Water Leaking on Floor', text: 'Puddle of water collects under vegetable crisper and leaks onto kitchen floor.' },
        { label: 'Excess Frost Buildup', text: 'Thick layer of ice blocking freezer vents and fan is rattling.' }
      ],
      brands: {
        'LG': [
          'Single Door Direct Cool (Smart Inverter 185L/190L)',
          'Double Door Frost Free (Smart Inverter 242L/260L/322L)',
          'Side-by-Side Inverter (InstaView Door-in-Door 655L)',
          'French Door Multi-Door Inverter (594L)',
          'Bottom Mount Frost Free (Dual Fridge 308L)'
        ],
        'Samsung': [
          'Double Door Frost Free (Digital Inverter Twin Cooling 253L/324L)',
          'Single Door Direct Cool (Digi-Touch Cool 183L/198L)',
          'Side-by-Side Inverter (SpaceMax 653L)',
          'Curd Maestro Convertible Double Door',
          'French Door Family Hub (650L)'
        ],
        'Whirlpool': [
          'Double Door Frost Free (Intellifresh Inverter 245L/265L)',
          'Single Door Direct Cool (IceMagic Pro 192L)',
          'Triple Door Multi-Door Frost Free (Protton 240L/300L)',
          'Bottom Mount Inverter 340L'
        ],
        'Haier': [
          'Double Door Frost Free (Triple Inverter 256L/328L 8-in-1 Convertible)',
          'Single Door Direct Cool (Diamond Edge 190L)',
          'Side-by-Side Twin Inverter (570L Expert)',
          'Bottom Mounted Refrigerator 325L'
        ],
        'Godrej': [
          'Single Door Direct Cool (Edge Neo 180L/192L)',
          'Double Door Frost Free (Eon Vibe Inverter 236L/260L)',
          'Side-by-Side Inverter (564L Multi Air Flow)'
        ],
        'Panasonic': [
          'Double Door Frost Free (Prime Convertible AG Clean 260L/307L)',
          'Single Door Direct Cool (197L)',
          'Multi-Door Bottom Freezer Inverter (336L)'
        ],
        'Other': [
          'Single Door Direct Cool',
          'Double Door Frost Free',
          'Side-by-Side Inverter',
          'French Door',
          'Multi-Door Inverter',
          'Other Refrigerator Model'
        ]
      }
    },

    'Air Conditioner': {
      id: 'air-conditioner',
      displayName: 'Air Conditioner',
      icon: 'bi-wind',
      defaultBrand: 'Daikin',
      defaultModel: 'Split Inverter AC',
      sampleQueries: [
        { label: 'Blowing Warm Air', text: 'Fan blows air but no cooling or chilling, outdoor compressor not kicking in.' },
        { label: 'Water Dripping Indoors', text: 'Water dripping from bottom edge of indoor AC unit onto wall.' },
        { label: 'Foul Odor / Low Airflow', text: 'Musty odor and very weak air throw even when fan speed is set to High.' }
      ],
      brands: {
        'Daikin': [
          'Split Inverter AC (1.5 Ton 5-Star Copper PM2.5)',
          'Split Inverter AC (1.0 Ton 3-Star Dual Flap)',
          'Window AC (1.5 Ton 3-Star Fixed Speed)',
          'Cassette AC Inverter (2.0 Ton Commercial)',
          '5-Star Dual Inverter Neo Series'
        ],
        'Voltas': [
          'Split Inverter AC (1.5 Ton 5-Star Adjustable Inverter)',
          'Split Inverter AC (1.0 Ton 3-Star Copper)',
          'Window AC (1.5 Ton 3-Star / 5-Star Fixed Speed)',
          'All-Weather Inverter Dual Stage',
          'Cassette Ceiling Unit (2.0 Ton)'
        ],
        'Blue Star': [
          'Split Inverter AC (1.5 Ton 5-Star Smart Inverter WiFi)',
          'Split Inverter AC (1.0 Ton 3-Star Heavy Duty)',
          'Window AC (1.5 Ton 3-Star High Energy)',
          'Inverter Cassette AC (2.0 / 3.0 Ton)'
        ],
        'Hitachi': [
          'Split Inverter AC (1.5 Ton 5-Star Kashikoi Expandable)',
          'Split Inverter AC (1.0 Ton 3-Star Yoshi Series)',
          'Window AC (1.5 Ton 3-Star Raw Series)',
          'Inverter Quad-Split Ductless'
        ],
        'Carrier': [
          'Split Inverter AC (1.5 Ton 5-Star Flexicool Convertible)',
          'Split Inverter AC (1.0 Ton 3-Star Ester Inverter)',
          'Window AC (1.5 Ton 3-Star Super Turbo)',
          'Commercial Cassette AC 2.5 Ton'
        ],
        'LG': [
          'Split Inverter AC (1.5 Ton 5-Star AI DUAL Inverter Super Convertible 6-in-1)',
          'Split Inverter AC (1.0 Ton 4-Star AI Inverter)',
          'Window AC (1.5 Ton 5-Star Dual Inverter)',
          'LG Smart WiFi Inverter AC'
        ],
        'Mitsubishi': [
          'Split Heavy Duty Inverter AC (1.5 Ton 5-Star SRK Series)',
          'Heavy Duty 2.0 Ton Tropical Inverter',
          'Ceiling Cassette 4-Way Flow Inverter'
        ],
        'Other': [
          'Split Inverter AC',
          'Window AC',
          'Cassette AC',
          '5-Star Dual Inverter',
          'Tower AC',
          'Other AC Model'
        ]
      }
    },

    'Television': {
      id: 'television',
      displayName: 'Television',
      icon: 'bi-tv',
      defaultBrand: 'Sony',
      defaultModel: 'Smart LED TV',
      sampleQueries: [
        { label: 'Audio Works, Screen Black', text: 'Sound is clearly audible but TV display screen is completely dark.' },
        { label: 'Vertical / Horizontal Lines', text: 'Distorted vertical lines or flickering colored bars appearing across panel.' },
        { label: 'No Power / Red Blinking', text: 'Standby light blinks repeatedly but TV does not turn on from remote.' }
      ],
      brands: {
        'Sony': [
          'Bravia 4K Ultra HD Smart Google LED TV (43" / 55" / 65")',
          'Bravia XR OLED 4K HDR TV (55" / 65")',
          'Full HD LED Smart TV (32" / 43")',
          'Bravia X80L / X90L Premium Full Array',
          'Mini LED 4K Gaming TV'
        ],
        'Samsung': [
          'Crystal 4K UHD Smart TV (43" / 50" / 55")',
          'Neo QLED 4K Smart TV (55" / 65")',
          'The Frame QLED 4K Lifestyle TV (55")',
          'OLED 4K S90C Ultra Smooth (55" / 65")',
          'HD Ready Smart LED TV (32" T4340)'
        ],
        'LG': [
          '4K UHD Smart WebOS LED TV (43" / 50" / 55")',
          'LG OLED C3 / G3 Cinema Series 4K (55" / 65")',
          'QNED MiniLED 4K Smart TV (55" / 65")',
          'NanoCell 4K UHD LED TV',
          'Full HD Smart LED TV (32" / 43")'
        ],
        'Mi': [
          'Mi 4K Series Dolby Vision Smart TV (43" / 50" / 55")',
          'Redmi Smart LED TV (32" / 43" Full HD)',
          'Xiaomi Smart TV X Pro 4K (50" / 55")',
          'Xiaomi OLED Vision 55-inch 4K'
        ],
        'OnePlus': [
          'OnePlus TV Y Series Full HD / HD (32" / 43")',
          'OnePlus TV U1S 4K Ultra HD (50" / 55" / 65")',
          'OnePlus TV Q2 Pro 4K QLED 65-inch'
        ],
        'TCL': [
          'TCL 4K Google TV (43" / 50" / 55" P635)',
          'TCL QLED 4K Smart TV with Dolby Atmos (55" C645)',
          'TCL Mini LED 4K Gaming TV 144Hz (55" / 65")'
        ],
        'Vu': [
          'Vu GloLED 4K Smart TV (43" / 50" / 55" / 65")',
          'Vu Masterpiece 4K QLED Armani Series',
          'Vu Premium HD Smart LED TV (32" / 43")'
        ],
        'Other': [
          'Smart LED TV',
          '4K UHD Smart TV',
          'OLED Display',
          'QLED Smart TV',
          'Full HD LED TV',
          'Other TV Model'
        ]
      }
    }
  };

  /**
   * Helper methods for querying the taxonomy
   */
  const DeviceCatalogHelper = {
    getCategories: function () {
      return Object.keys(DEVICE_CATALOG);
    },

    getCategoryData: function (categoryName) {
      return DEVICE_CATALOG[categoryName] || null;
    },

    getBrandsForCategory: function (categoryName) {
      const cat = DEVICE_CATALOG[categoryName];
      if (!cat || !cat.brands) return ['Other'];
      return Object.keys(cat.brands);
    },

    getModelsForCategoryAndBrand: function (categoryName, brandName) {
      const cat = DEVICE_CATALOG[categoryName];
      if (!cat || !cat.brands) return [];
      if (brandName && cat.brands[brandName]) {
        return cat.brands[brandName];
      }
      if (cat.brands['Other']) {
        return cat.brands['Other'];
      }
      const allModels = [];
      Object.keys(cat.brands).forEach(function (b) {
        cat.brands[b].forEach(function (m) {
          if (allModels.indexOf(m) === -1) allModels.push(m);
        });
      });
      return allModels;
    },

    getSampleQueries: function (categoryName) {
      const cat = DEVICE_CATALOG[categoryName];
      return (cat && cat.sampleQueries) ? cat.sampleQueries : [];
    },

    isValidCombination: function (categoryName, brandName, modelName) {
      if (!categoryName) return false;
      const cat = DEVICE_CATALOG[categoryName];
      if (!cat) return false;
      if (!brandName || !modelName) return false;

      // Check if brand is in category
      const brands = Object.keys(cat.brands);
      const hasBrand = brands.some(function (b) {
        return b.toLowerCase() === brandName.toLowerCase();
      });

      // Special check: ensure models of other categories are NOT matched
      // e.g. Washing machine models under Desktop PC
      const washingMachineModels = ['front load', 'top load', 'semi-automatic', 'twin tub', 'inverter direct drive', 'washer dryer'];
      const isWashingMachineModel = washingMachineModels.some(function (wm) {
        return modelName.toLowerCase().indexOf(wm) !== -1;
      });

      if (categoryName !== 'Washing Machine' && isWashingMachineModel) {
        return false;
      }

      // Check if model belongs to category
      let modelFound = false;
      Object.keys(cat.brands).forEach(function (b) {
        cat.brands[b].forEach(function (m) {
          if (m.toLowerCase() === modelName.toLowerCase() || modelName.toLowerCase().indexOf(m.toLowerCase()) !== -1 || m.toLowerCase().indexOf(modelName.toLowerCase()) !== -1) {
            modelFound = true;
          }
        });
      });

      return hasBrand || modelFound;
    }
  };

  global.FC_DEVICE_CATALOG = DEVICE_CATALOG;
  global.FCDeviceCatalog = DeviceCatalogHelper;

})(typeof window !== 'undefined' ? window : this);
