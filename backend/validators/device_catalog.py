"""
FIXCONNECT - Backend Device & Appliance Taxonomy Catalog Validator
Enforces Category -> Brand -> Model compatibility and prevents cross-category mismatch.
"""

from typing import Tuple, List, Dict

DEVICE_CATEGORIES: Dict[str, Dict[str, List[str]]] = {
    'Desktop PC': {
        'aliases': ['desktop', 'desktop pc', 'computer', 'pc', 'cpu'],
        'brands': ['HP', 'Dell', 'Lenovo', 'Apple iMac', 'Apple', 'Custom Build', 'Asus', 'Acer', 'MSI', 'Gigabyte', 'Other'],
        'models': [
            'Tower PC', 'Mini PC', 'All-in-One', 'Workstation', 'Gaming Rig',
            'Custom ATX Mid-Tower PC', 'Custom Mini-ITX Compact Build', 'Deep Learning / AI Workstation',
            'Pavilion Desktop Tower', 'OMEN Gaming Desktop', 'HP Slim Desktop', 'Envy All-in-One 32',
            'Inspiron Compact Desktop', 'OptiPlex Micro / SFF Tower', 'Alienware Aurora Gaming Rig',
            'IdeaCentre 5i Tower', 'ThinkCentre M-Series Tiny / SFF', 'Legion Tower Gaming PC',
            'iMac 24-inch', 'iMac 27-inch 5K Retina', 'Mac mini', 'Mac Studio', 'Mac Pro Tower'
        ],
        'exclusive_keywords': ['desktop', 'tower pc', 'mini pc', 'all-in-one', 'workstation', 'gaming rig', 'atx', 'optiplex', 'thinkcentre', 'imac', 'mac mini', 'mac studio', 'prodesk']
    },
    'Laptop': {
        'aliases': ['laptop', 'notebook', 'macbook'],
        'brands': ['Dell', 'HP', 'Lenovo', 'Apple', 'Asus', 'Acer', 'MSI', 'Other'],
        'models': [
            'Ultrabook', 'Gaming Laptop', 'MacBook Pro/Air', 'Business Notebook', '2-in-1 Convertible',
            'XPS 13 / 15 Ultrabook', 'Inspiron 15 Thin & Light', 'Latitude Commercial Notebook',
            'Spectre x360 2-in-1', 'Pavilion 15 Everyday Laptop', 'ThinkPad X1 Carbon', 'ThinkPad T-Series',
            'MacBook Air 13-inch', 'MacBook Pro 14-inch', 'ZenBook 14 OLED', 'ROG Zephyrus', 'TUF Gaming'
        ],
        'exclusive_keywords': ['ultrabook', 'laptop', 'notebook', 'macbook', 'thinkpad', 'zenbook', 'latitude', 'spectre x360', 'gaming laptop']
    },
    'Mobile & Tablet': {
        'aliases': ['mobile', 'tablet', 'mobile & tablet', 'smartphone', 'phone', 'ipad'],
        'brands': ['Apple', 'Samsung', 'OnePlus', 'Xiaomi', 'Vivo', 'Oppo', 'Realme', 'Other'],
        'models': [
            'Flagship Smartphone', 'Android Tablet', 'iPad Pro/Air', 'Foldable Smartphone', 'Budget Smartphone',
            'iPhone 15 Pro / Pro Max', 'iPhone 15 / 15 Plus', 'Galaxy S24 / S24 Ultra', 'Galaxy Z Fold 5',
            'OnePlus 12 / 12R', 'Redmi Note 13', 'Xiaomi Pad 6', 'iPad Air', 'iPad mini'
        ],
        'exclusive_keywords': ['smartphone', 'iphone', 'ipad', 'galaxy s24', 'galaxy tab', 'oneplus', 'redmi', 'foldable smartphone']
    },
    'Microwave': {
        'aliases': ['microwave', 'microwave oven', 'oven'],
        'brands': ['LG', 'IFB', 'Samsung', 'Bajaj', 'Panasonic', 'Morphy Richards', 'Other'],
        'models': [
            'Solo Microwave', 'Grill Microwave', 'Convection Microwave', 'Built-in Oven',
            'Charcoal Convection Microwave', 'NeoChef Smart Inverter Solo', 'Baker Series Convection Microwave'
        ],
        'exclusive_keywords': ['microwave', 'solo microwave', 'grill microwave', 'convection microwave', 'neochef', 'hotblast']
    },
    'Printer': {
        'aliases': ['printer', 'scanner', 'all-in-one printer'],
        'brands': ['HP', 'Canon', 'Epson', 'Brother', 'Other'],
        'models': [
            'Ink Tank All-in-One', 'Laser Monochrome', 'Color Laser', 'Photo Inkjet', 'Dot Matrix / POS',
            'Smart Tank 580', 'LaserJet Pro MFP', 'EcoTank L3210', 'PIXMA MegaTank', 'DCP-T520W'
        ],
        'exclusive_keywords': ['ink tank', 'laserjet', 'ecotank', 'pixma', 'imageclass', 'monochrome laser', 'color laser', 'deskjet']
    },
    'Kitchen Appliances': {
        'aliases': ['kitchen appliances', 'kitchen', 'mixer', 'cooktop', 'purifier', 'chimney'],
        'brands': ['Prestige', 'Philips', 'Preethi', 'Kent', 'Aquaguard', 'Faber', 'Bosch', 'Other'],
        'models': [
            'Induction Cooktop', 'Mixer Grinder', 'RO Water Purifier', 'Kitchen Chimney', 'Food Processor', 'Electric Kettle',
            'Induction Cooktop PIC 20.0', 'Iris 750W Mixer Grinder', 'Kent Grand Plus RO', 'Aquaguard Marvel NXT'
        ],
        'exclusive_keywords': ['induction cooktop', 'mixer grinder', 'water purifier', 'chimney', 'food processor', 'electric kettle']
    },
    'Washing Machine': {
        'aliases': ['washing machine', 'washer', 'laundry'],
        'brands': ['Samsung', 'LG', 'Whirlpool', 'IFB', 'Bosch', 'Godrej', 'Haier', 'Other'],
        'models': [
            'Front Load Fully Automatic', 'Top Load Fully Automatic', 'Semi-Automatic Twin Tub',
            'Inverter Direct Drive Model', 'Washer Dryer Combo', 'Inverter 7kg', 'Inverter 8kg'
        ],
        'exclusive_keywords': ['front load', 'top load', 'semi-automatic', 'twin tub', 'direct drive', 'ecobubble', 'wash cycle', 'washer dryer']
    },
    'Refrigerator': {
        'aliases': ['refrigerator', 'fridge'],
        'brands': ['LG', 'Samsung', 'Whirlpool', 'Haier', 'Godrej', 'Panasonic', 'Other'],
        'models': [
            'Single Door Direct Cool', 'Double Door Frost Free', 'Side-by-Side Inverter', 'French Door Multi-Door',
            'Direct Cool 190L', 'Frost Free 260L', 'InstaView Door-in-Door'
        ],
        'exclusive_keywords': ['frost free', 'direct cool', 'side-by-side', 'single door', 'double door', 'french door', 'deep freezer']
    },
    'Air Conditioner': {
        'aliases': ['air conditioner', 'ac', 'air conditioning'],
        'brands': ['Daikin', 'Voltas', 'Blue Star', 'Hitachi', 'Carrier', 'LG', 'Mitsubishi', 'Other'],
        'models': [
            'Split Inverter AC', 'Window AC', 'Cassette AC', '5-Star Dual Inverter', 'Tower AC',
            '1.5 Ton 5-Star Copper', 'Split Inverter AC 1.5 Ton'
        ],
        'exclusive_keywords': ['split inverter', 'window ac', 'cassette ac', 'dual inverter', 'tower ac', '1.5 ton', '1.0 ton', '2.0 ton']
    },
    'Television': {
        'aliases': ['television', 'tv', 'smart tv', 'display panel'],
        'brands': ['Sony', 'Samsung', 'LG', 'Mi', 'OnePlus', 'TCL', 'Vu', 'Other'],
        'models': [
            'Smart LED TV', '4K UHD Smart TV', 'OLED Display', 'QLED Smart TV', 'Full HD LED TV',
            'Bravia 4K Ultra HD', 'Crystal 4K UHD', 'QNED MiniLED'
        ],
        'exclusive_keywords': ['smart led', 'oled', 'qled', '4k uhd', 'bravia', 'crystal 4k', 'google tv', 'android tv', 'full hd led']
    }
}


def canonicalize_category(cat_name: str) -> str:
    """Finds the canonical category key for a given input name."""
    if not cat_name or not isinstance(cat_name, str):
        return ""
    clean = cat_name.strip().lower()
    for canon, data in DEVICE_CATEGORIES.items():
        if canon.lower() == clean:
            return canon
        if clean in data['aliases']:
            return canon
    return ""


def validate_device_compatibility(category: str, brand: str = "", model: str = "") -> Tuple[bool, str]:
    """
    Validates that category, brand, and model do not violate cross-category rules.
    Specifically rejects mismatch scenarios like:
    - Desktop PC with Washing Machine model (e.g. Front Load Fully Automatic)
    - Laptop with Refrigerator model (e.g. Double Door Frost Free)
    """
    if not category:
        return True, ""

    canon_cat = canonicalize_category(category)
    if not canon_cat:
        # Unknown custom category is permitted if reasonable
        return True, ""

    model_clean = (model or "").strip().lower()
    if not model_clean:
        return True, ""

    # Check for cross-category exclusive signature collisions
    for other_cat, data in DEVICE_CATEGORIES.items():
        if other_cat == canon_cat:
            continue

        for kw in data['exclusive_keywords']:
            if kw in model_clean:
                # Collision detected: the model contains signature exclusive to another category
                return False, f"Selected model '{model}' is incompatible with category '{category}'. '{model}' belongs to '{other_cat}'."

    return True, ""
