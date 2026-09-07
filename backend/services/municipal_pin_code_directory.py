"""
FixConnect - Municipal Postal PIN Code & Urban Ward Directory
=============================================================
Authoritative postal index number (PIN code), ward subdivision, and GPS centroid directory
for the Andhra Pradesh Capital Region:
- Vijayawada Urban & Suburban (520001 - 520015, 521104 - 521225)
- Guntur City & Peripheral Circles (522001 - 522034)
- Amaravati Capital Core, Mangalagiri & Tadepalli (522501 - 522503)

Used by field technicians for dispatch verification, travel time computation,
and territorial spare parts allocation.

Zero external geocoding API dependencies - pure Python internal directory.
"""

from typing import Dict, List, Tuple, Optional, Any


class MunicipalPinCodeDirectoryEngine:
    """
    Postal code and urban locality geocoding directory engine.
    """

    POSTAL_DIRECTORY = {
        # =====================================================================
        # VIJAYAWADA URBAN DIVISIONS (520001 - 520015)
        # =====================================================================
        "520001": {
            "pin_code": "520001",
            "locality_name": "One Town (Old City & Kaleswara Rao Market)",
            "city": "Vijayawada",
            "district": "NTR District",
            "lat": 16.5180,
            "lon": 80.6120,
            "assigned_depot": "DEPOT_ONE_TOWN_02",
            "transit_congestion_weight": 1.45,
            "major_landmarks": ["Kanaka Durga Temple", "Kaleswara Rao Market", "Prakasam Barrage North End", "Chitti Nagar Tunnel"]
        },
        "520002": {
            "pin_code": "520002",
            "locality_name": "Governorpet & Museum Road",
            "city": "Vijayawada",
            "district": "NTR District",
            "lat": 16.5120,
            "lon": 80.6350,
            "assigned_depot": "DEPOT_ONE_TOWN_02",
            "transit_congestion_weight": 1.40,
            "major_landmarks": ["Victoria Jubilee Museum", "Besant Road Shopping District", "Apsara Theatre", "Old Bus Stand"]
        },
        "520003": {
            "pin_code": "520003",
            "locality_name": "Gandhinagar Commercial Sector",
            "city": "Vijayawada",
            "district": "NTR District",
            "lat": 16.5210,
            "lon": 80.6310,
            "assigned_depot": "DEPOT_ONE_TOWN_02",
            "transit_congestion_weight": 1.35,
            "major_landmarks": ["Gandhinagar Wholesale Market", "Alankar Theatre", "Press Club", "Sub Collector Office"]
        },
        "520004": {
            "pin_code": "520004",
            "locality_name": "Maruthinagar & Machavaram Down",
            "city": "Vijayawada",
            "district": "NTR District",
            "lat": 16.5130,
            "lon": 80.6550,
            "assigned_depot": "DEPOT_BENZ_CIRCLE_01",
            "transit_congestion_weight": 1.25,
            "major_landmarks": ["Machavaram Police Station", "SRR & CVR College", "Maruthinagar Main Road"]
        },
        "520005": {
            "pin_code": "520005",
            "locality_name": "Gunadala & Mary Matha Shrine Foothills",
            "city": "Vijayawada",
            "district": "NTR District",
            "lat": 16.5180,
            "lon": 80.6720,
            "assigned_depot": "DEPOT_EAST_04",
            "transit_congestion_weight": 1.30,
            "major_landmarks": ["Gunadala Mary Matha Church", "Padmavathi Ghat", "St. Joseph Dental College"]
        },
        "520007": {
            "pin_code": "520007",
            "locality_name": "Auto Nagar Industrial Hub & Kanuru Junction",
            "city": "Vijayawada",
            "district": "NTR District",
            "lat": 16.4950,
            "lon": 80.6780,
            "assigned_depot": "DEPOT_AUTONAGAR_MAIN",
            "transit_congestion_weight": 1.15,
            "major_landmarks": ["Auto Nagar Gate 1", "APIIC Industrial Park", "VR Siddhartha Engineering College Road"]
        },
        "520008": {
            "pin_code": "520008",
            "locality_name": "Patamata & Modern High School Area",
            "city": "Vijayawada",
            "district": "NTR District",
            "lat": 16.4980,
            "lon": 80.6620,
            "assigned_depot": "DEPOT_BENZ_CIRCLE_01",
            "transit_congestion_weight": 1.30,
            "major_landmarks": ["Patamata High School Road", "Time Hospital", "Pantakaluva Road Junction"]
        },
        "520010": {
            "pin_code": "520010",
            "locality_name": "Benz Circle & MG Road High Street",
            "city": "Vijayawada",
            "district": "NTR District",
            "lat": 16.5033,
            "lon": 80.6557,
            "assigned_depot": "DEPOT_BENZ_CIRCLE_01",
            "transit_congestion_weight": 1.50,
            "major_landmarks": ["Benz Circle Flyover", "PVP Square Mall", "Trendset Mall", "Jyothi Mahal"]
        },
        "520011": {
            "pin_code": "520011",
            "locality_name": "Satyanarayanapuram Railway Quarters",
            "city": "Vijayawada",
            "district": "NTR District",
            "lat": 16.5270,
            "lon": 80.6380,
            "assigned_depot": "DEPOT_ONE_TOWN_02",
            "transit_congestion_weight": 1.25,
            "major_landmarks": ["Satyanarayanapuram Main Road", "Sivaji Cafe Center", "Railway Running Shed"]
        },
        "520012": {
            "pin_code": "520012",
            "locality_name": "Bhavanipuram & Gollapudi Bypass Junction",
            "city": "Vijayawada",
            "district": "NTR District",
            "lat": 16.5220,
            "lon": 80.6020,
            "assigned_depot": "DEPOT_WEST_03",
            "transit_congestion_weight": 1.35,
            "major_landmarks": ["Bhavani Island Boat Jetty", "Gollapudi Wholesale Grain Market", "Swathi Theatre Center"]
        },
        "520013": {
            "pin_code": "520013",
            "locality_name": "Kedareswarapet & Kothapet Market",
            "city": "Vijayawada",
            "district": "NTR District",
            "lat": 16.5250,
            "lon": 80.6220,
            "assigned_depot": "DEPOT_ONE_TOWN_02",
            "transit_congestion_weight": 1.30,
            "major_landmarks": ["Milk Project Dairy", "Kedareswarapet Vegetable Market", "Chitti Nagar Junction"]
        },
        "520015": {
            "pin_code": "520015",
            "locality_name": "Payakapuram & Rajiv Nagar Colony",
            "city": "Vijayawada",
            "district": "NTR District",
            "lat": 16.5450,
            "lon": 80.6450,
            "assigned_depot": "DEPOT_EAST_04",
            "transit_congestion_weight": 1.20,
            "major_landmarks": ["Kandrika Center", "Payakapuram Water Tank", "Rajiv Nagar Housing Board"]
        },

        # =====================================================================
        # GUNTUR CITY SECTORS (522001 - 522034)
        # =====================================================================
        "522001": {
            "pin_code": "522001",
            "locality_name": "Guntur Head Post Office & Old Guntur",
            "city": "Guntur",
            "district": "Guntur District",
            "lat": 16.3020,
            "lon": 80.4480,
            "assigned_depot": "DEPOT_GUNTUR_CENTRAL",
            "transit_congestion_weight": 1.35,
            "major_landmarks": ["Guntur Railway Station", "Jinnah Tower", "Kothapet Fruit Market", "Municipal Corporation Office"]
        },
        "522002": {
            "pin_code": "522002",
            "locality_name": "Brodipet Commercial High Street",
            "city": "Guntur",
            "district": "Guntur District",
            "lat": 16.3080,
            "lon": 80.4420,
            "assigned_depot": "DEPOT_GUNTUR_CENTRAL",
            "transit_congestion_weight": 1.45,
            "major_landmarks": ["Brodipet 4/2 Center", "Sankar Vilas Flyover", "Hindu College", "Naaz Center"]
        },
        "522004": {
            "pin_code": "522004",
            "locality_name": "Kothapet & Lalapet Market District",
            "city": "Guntur",
            "district": "Guntur District",
            "lat": 16.2950,
            "lon": 80.4550,
            "assigned_depot": "DEPOT_GUNTUR_CENTRAL",
            "transit_congestion_weight": 1.40,
            "major_landmarks": ["Chilli Yard", "Lalapet Police Station", "Guntur Medical College Hospital (GGH)"]
        },
        "522006": {
            "pin_code": "522006",
            "locality_name": "Pattabhipuram Residential Extension",
            "city": "Guntur",
            "district": "Guntur District",
            "lat": 16.3150,
            "lon": 80.4280,
            "assigned_depot": "DEPOT_GUNTUR_CENTRAL",
            "transit_congestion_weight": 1.20,
            "major_landmarks": ["Pattabhipuram Main Road", "Ravi Chettu Center", "St. Ignatius Church"]
        },
        "522007": {
            "pin_code": "522007",
            "locality_name": "Vidyanagar & Collectorate Enclave",
            "city": "Guntur",
            "district": "Guntur District",
            "lat": 16.3220,
            "lon": 80.4180,
            "assigned_depot": "DEPOT_GUNTUR_CENTRAL",
            "transit_congestion_weight": 1.15,
            "major_landmarks": ["District Collector Office", "Police Parade Grounds", "Vidyanagar Park"]
        },

        # =====================================================================
        # AMARAVATI CAPITAL REGION & MANGALAGIRI (522501 - 522503)
        # =====================================================================
        "522501": {
            "pin_code": "522501",
            "locality_name": "Tadepalli & Buckingham Canal Riverside",
            "city": "Amaravati",
            "district": "Guntur District",
            "lat": 16.4820,
            "lon": 80.6050,
            "assigned_depot": "DEPOT_AMARAVATI_NORTH",
            "transit_congestion_weight": 1.25,
            "major_landmarks": ["Kanakadurga Varadhi Bridge", "Tadepalli Bypass", "Mahanadu Road"]
        },
        "522503": {
            "pin_code": "522503",
            "locality_name": "Mangalagiri & AIIMS Medical Campus",
            "city": "Amaravati",
            "district": "Guntur District",
            "lat": 16.4350,
            "lon": 80.5650,
            "assigned_depot": "DEPOT_AMARAVATI_NORTH",
            "transit_congestion_weight": 1.20,
            "major_landmarks": ["AIIMS Mangalagiri Hospital", "Panakala Lakshmi Narasimha Swamy Temple", "AP Police Headquarters"]
        }
    }

    def __init__(self):
        self._cache = {}

    def lookup_by_pincode(self, pin_code: str) -> Optional[Dict[str, Any]]:
        """Lookup municipal details by postal index number."""
        clean_pin = pin_code.strip()
        return self.POSTAL_DIRECTORY.get(clean_pin)

    def find_nearest_pincode(self, lat: float, lon: float) -> Dict[str, Any]:
        """Find the geographically closest PIN code area using Haversine distance."""
        best_pin = None
        min_dist_km = float('inf')

        for pin, data in self.POSTAL_DIRECTORY.items():
            # Haversine distance
            dlat = math.radians(data['lat'] - lat)
            dlon = math.radians(data['lon'] - lon)
            a = math.sin(dlat / 2.0)**2 + math.cos(math.radians(lat)) * math.cos(math.radians(data['lat'])) * math.sin(dlon / 2.0)**2
            c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
            dist = 6371.0 * c

            if dist < min_dist_km:
                min_dist_km = dist
                best_pin = data

        return {
            "matched_record": best_pin,
            "distance_km": round(min_dist_km, 2)
        }

    def search_localities_by_name(self, query: str) -> List[Dict[str, Any]]:
        """Search localities and landmarks by freeform text."""
        q = query.strip().upper()
        results = []

        for pin, data in self.POSTAL_DIRECTORY.items():
            name_match = q in data['locality_name'].upper()
            city_match = q in data['city'].upper()
            landmark_match = any(q in lm.upper() for lm in data['major_landmarks'])

            if name_match or city_match or landmark_match:
                results.append(data)

        return results


# Global singleton instance
municipal_pincode_directory = MunicipalPinCodeDirectoryEngine()
