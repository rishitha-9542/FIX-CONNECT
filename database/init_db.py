"""
FIXCONNECT - Database Initialization & Seed Runner
Supports MySQL with automated SQLite fallback for local development/testing.
ZERO external API dependencies.
"""

import os
import sys
import re

# Add project root to sys.path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from backend.config import Config
from backend.extensions import db
from backend.app import create_app


def execute_sql_file_mysql(connection, filepath):
    """Executes a SQL script file statement by statement on MySQL connection."""
    with open(filepath, 'r', encoding='utf-8') as f:
        sql_content = f.read()

    # Split on semicolon while ignoring comments
    statements = []
    current_stmt = []
    for line in sql_content.splitlines():
        trimmed = line.strip()
        if not trimmed or trimmed.startswith('--') or trimmed.startswith('/*'):
            continue
        current_stmt.append(line)
        if trimmed.endswith(';'):
            stmt = '\n'.join(current_stmt).strip()
            if stmt:
                statements.append(stmt)
            current_stmt = []

    cursor = connection.cursor()
    for stmt in statements:
        # Skip USE statement if handled already
        if stmt.upper().startswith('USE '):
            continue
        try:
            cursor.execute(stmt)
        except Exception as e:
            print(f"Warning executing statement: {e}\nStatement snippet: {stmt[:100]}...")
    connection.commit()
    cursor.close()


def try_init_mysql():
    """Attempts to connect to MySQL and execute schema.sql and seed.sql."""
    try:
        import mysql.connector
        from mysql.connector import errorcode

        user = os.getenv('MYSQL_USER', 'root')
        password = os.getenv('MYSQL_PASSWORD', '')
        host = os.getenv('MYSQL_HOST', 'localhost')
        port = int(os.getenv('MYSQL_PORT', 3306))
        db_name = os.getenv('MYSQL_DB', 'fixconnect_db')

        print(f"Attempting connection to MySQL at {host}:{port} as '{user}'...")
        conn = mysql.connector.connect(
            user=user,
            password=password,
            host=host,
            port=port
        )
        cursor = conn.cursor()
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {db_name} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;")
        cursor.close()
        conn.database = db_name

        print(f"Connected to MySQL database '{db_name}'. Running schema.sql...")
        schema_path = os.path.join(os.path.dirname(__file__), 'schema.sql')
        execute_sql_file_mysql(conn, schema_path)
        print("Schema successfully applied to MySQL.")

        seed_path = os.path.join(os.path.dirname(__file__), 'seed.sql')
        print(f"Populating MySQL database with seed data from {seed_path}...")
        execute_sql_file_mysql(conn, seed_path)
        print("Seed data successfully populated in MySQL.")
        conn.close()
        return True
    except Exception as exc:
        print(f"MySQL connection/initialization was not completed: {exc}")
        return False


def init_database(app=None):
    """Initializes the database schema and seeds default data via SQLAlchemy ORM."""
    if app is None:
        app = create_app()

    with app.app_context():
        # If MySQL is configured and reachable, run schema.sql & seed.sql
        if 'mysql' in app.config.get('SQLALCHEMY_DATABASE_URI', ''):
            try_init_mysql()
        else:
            db.create_all()
            print("SQLAlchemy database tables verified.")
            
            # Seed supported languages for Phase 3
            try:
                from backend.models.ai import SupportedLanguage
                if not SupportedLanguage.query.first():
                    l_en = SupportedLanguage(code='en', name='English', native_name='English', direction='ltr', is_active=True)
                    l_te = SupportedLanguage(code='te', name='Telugu', native_name='తెలుగు', direction='ltr', is_active=True)
                    l_hi = SupportedLanguage(code='hi', name='Hindi', native_name='हिन्दी', direction='ltr', is_active=True)
                    db.session.add_all([l_en, l_te, l_hi])
                    db.session.commit()
                    print("Phase 3 Supported Languages seeded (en, te, hi).")
            except Exception as e:
                print(f"Supported languages check error: {e}")
                
            seed_via_models(app)



def seed_via_models(app):
    """Populates data using SQLAlchemy models (works seamlessly for both MySQL and SQLite)."""
    with app.app_context():
        from backend.models import (
            User, Customer, Technician, Admin, TechnicianVerification,
            Skill, DeviceCategory, Problem, Solution, ServiceArea,
            Booking, BookingStatusHistory, Inspection, Estimate, EstimateItem,
            Payment, Review, Complaint, ComplaintUpdate, Notification,
            Reliability, RepairRecord
        )
        from datetime import date, datetime, timedelta

        # Check if already seeded
        if User.query.first():
            print("Database already contains user records. Skipping seed.")
            return

        print("Seeding initial data via SQLAlchemy models...")

        # 1. Users
        # Default test password hash for 'password123'
        from werkzeug.security import generate_password_hash
        pwd_hash = generate_password_hash('password123')

        u_cust1 = User(id=1, email='vivek@fixconnect.local', password_hash=pwd_hash, role='CUSTOMER', phone='+91 98480 22334', status='ACTIVE')
        u_cust2 = User(id=2, email='priya.sharma@fixconnect.local', password_hash=pwd_hash, role='CUSTOMER', phone='+91 98480 55443', status='ACTIVE')
        u_cust3 = User(id=3, email='anand.reddy@fixconnect.local', password_hash=pwd_hash, role='CUSTOMER', phone='+91 98480 99887', status='ACTIVE')

        u_tech1 = User(id=4, email='ravi.kumar@fixconnect.pro', password_hash=pwd_hash, role='TECHNICIAN', phone='+91 98490 55667', status='ACTIVE')
        u_tech2 = User(id=5, email='suresh.babu@fixconnect.pro', password_hash=pwd_hash, role='TECHNICIAN', phone='+91 98491 11223', status='ACTIVE')
        u_tech3 = User(id=6, email='imran.khan@fixconnect.pro', password_hash=pwd_hash, role='TECHNICIAN', phone='+91 98492 33445', status='ACTIVE')
        u_tech4 = User(id=7, email='lakshmi.devi@fixconnect.pro', password_hash=pwd_hash, role='TECHNICIAN', phone='+91 98493 77889', status='ACTIVE')

        u_admin = User(id=8, email='admin@fixconnect.com', password_hash=pwd_hash, role='ADMIN', phone='+91 866 244 5566', status='ACTIVE')

        db.session.add_all([u_cust1, u_cust2, u_cust3, u_tech1, u_tech2, u_tech3, u_tech4, u_admin])
        db.session.commit()

        # 2. Customers
        c1 = Customer(id=1, user_id=1, name='Vivek Kumar', address='Flat 402, Sri Krishna Heights, Benz Circle', area='Benz Circle', city='Vijayawada', district='Krishna', state='Andhra Pradesh', pincode='520010', latitude=16.5062, longitude=80.6480)
        c2 = Customer(id=2, user_id=2, name='Priya Sharma', address='Door 12-4-8, Opposite Stella College, Ring Road', area='Ring Road', city='Vijayawada', district='Krishna', state='Andhra Pradesh', pincode='520008', latitude=16.5180, longitude=80.6650)
        c3 = Customer(id=3, user_id=3, name='Anand Reddy', address='Plot 45, Auto Nagar 1st Cross, Patamata', area='Patamata', city='Vijayawada', district='Krishna', state='Andhra Pradesh', pincode='520007', latitude=16.4950, longitude=80.6550)
        db.session.add_all([c1, c2, c3])

        # 3. Technicians
        t1 = Technician(id=1, user_id=4, name='Ravi Kumar', specialty='Washing Machine Specialist', experience_years=8, rating=4.85, reviews_count=168, completed_jobs=342, response_rate=96.0, on_time_rate=94.0, no_shows=1, reliability_score=92, inspection_fee=199.00, is_verified=True, availability='AVAILABLE', status='ACTIVE', base_area='Governorpet', city='Vijayawada', latitude=16.5135, longitude=80.6275, avatar_url='https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=150&auto=format&fit=crop&q=80')
        t2 = Technician(id=2, user_id=5, name='Suresh Babu', specialty='Refrigerator & AC Technician', experience_years=11, rating=4.90, reviews_count=214, completed_jobs=480, response_rate=98.0, on_time_rate=96.0, no_shows=0, reliability_score=97, inspection_fee=199.00, is_verified=True, availability='AVAILABLE', status='ACTIVE', base_area='Moghalrajpuram', city='Vijayawada', latitude=16.5020, longitude=80.6410, avatar_url='https://images.unsplash.com/photo-1500648767791-00dcc994a43e?w=150&auto=format&fit=crop&q=80')
        t3 = Technician(id=3, user_id=6, name='Imran Khan', specialty='TV & Audio Visual Master', experience_years=6, rating=4.70, reviews_count=92, completed_jobs=185, response_rate=92.0, on_time_rate=90.0, no_shows=2, reliability_score=86, inspection_fee=199.00, is_verified=True, availability='AVAILABLE', status='ACTIVE', base_area='Suryaraopet', city='Vijayawada', latitude=16.5100, longitude=80.6350, avatar_url='https://images.unsplash.com/photo-1472099645785-5658abf4ff4e?w=150&auto=format&fit=crop&q=80')
        t4 = Technician(id=4, user_id=7, name='Lakshmi Devi', specialty='Microwave & Kitchen Electronics', experience_years=9, rating=4.92, reviews_count=145, completed_jobs=290, response_rate=99.0, on_time_rate=98.0, no_shows=0, reliability_score=98, inspection_fee=199.00, is_verified=True, availability='AVAILABLE', status='ACTIVE', base_area='Bhavanipuram', city='Vijayawada', latitude=16.5250, longitude=80.6050, avatar_url='https://images.unsplash.com/photo-1573496359142-b8d87734a5a2?w=150&auto=format&fit=crop&q=80')
        db.session.add_all([t1, t2, t3, t4])

        # 4. Admin
        adm = Admin(id=1, user_id=8, name='FixConnect Operations Admin', designation='Chief Operations Lead', permissions_level='SUPER_ADMIN')
        db.session.add(adm)
        db.session.commit()

        # 5. Skills
        s1 = Skill(id=1, name='PCB Component Soldering', category='Electronics', description='Diagnosing micro-controller and power PCB board defects')
        s2 = Skill(id=2, name='Motor & Belt Replacement', category='Mechanical', description='Washing machine agitator and drive motor servicing')
        s3 = Skill(id=3, name='Compressor Gas Charging', category='Cooling', description='R134a/R600a eco-refrigerant vacuuming and leak testing')
        s4 = Skill(id=4, name='LED Backlight & Panel Repair', category='Display', description='COF bonding, LED strip repair and T-Con board testing')
        s5 = Skill(id=5, name='Magnetron & High Voltage Diode', category='Thermal', description='Microwave cavity wave guide and capacitor repair')
        s6 = Skill(id=6, name='Drain Pump & Valve Clearing', category='Plumbing', description='Inlet solenoid valves and blockage removal')
        db.session.add_all([s1, s2, s3, s4, s5, s6])
        db.session.commit()

        t1.skills.extend([s1, s2, s6])
        t2.skills.extend([s1, s3])
        t3.skills.extend([s1, s4])
        t4.skills.extend([s1, s5])
        db.session.commit()

        # 6. Categories
        dc1 = DeviceCategory(id=1, slug='washing-machine', name='Washing Machine', icon='bi-droplet-half', description='Front Load, Top Load & Semi-Automatic Washers')
        dc2 = DeviceCategory(id=2, slug='refrigerator', name='Refrigerator', icon='bi-snow', description='Single Door, Double Door, Side-by-Side & Inverters')
        dc3 = DeviceCategory(id=3, slug='air-conditioner', name='Air Conditioner', icon='bi-wind', description='Split AC, Window AC, Inverter AC units')
        dc4 = DeviceCategory(id=4, slug='television', name='Television', icon='bi-tv', description='Smart LED, OLED, 4K UHD Panels')
        dc5 = DeviceCategory(id=5, slug='microwave', name='Microwave Oven', icon='bi-box-seam', description='Convection, Grill and Solo Microwave Ovens')
        dc6 = DeviceCategory(id=6, slug='laptop', name='Laptop & Computer', icon='bi-laptop', description='Laptops, All-in-One PCs, Power Supplies')
        db.session.add_all([dc1, dc2, dc3, dc4, dc5, dc6])
        db.session.commit()

        # 7. Problems & Solutions
        p1 = Problem(
            id=1, category_id=1, symptom='Washing machine is ON but water is not entering',
            description='Power light is glowing, cycle started, but water does not fill the tub.',
            possible_causes='Blocked inlet mesh filter; Low household water pressure; Defective inlet solenoid valve; Faulty water level pressure switch',
            basic_checks='Check if main tap is fully open; Inspect and clean inlet hose filter mesh; Check if water flow is normal in household taps',
            suggested_solution='Clean inlet filter or replace defective dual-solenoid water inlet valve.',
            severity='MEDIUM'
        )
        p2 = Problem(
            id=2, category_id=1, symptom='Loud banging noise during spin cycle',
            description='Excessive vibration and banging sound during high speed drying cycle.',
            possible_causes='Unbalanced laundry load; Worn out tub suspension shock absorbers; Broken spider arm or tub bearings',
            basic_checks='Ensure machine is placed on flat, leveled floor; Do not overload heavy wet blankets together',
            suggested_solution='Level leveling feet or replace worn tub shock absorbers/bearings.',
            severity='HIGH'
        )
        p3 = Problem(
            id=3, category_id=2, symptom='Fridge compressor running but no cooling inside',
            description='Motor hums continuously, but freezer and fridge cabin remain warm.',
            possible_causes='Refrigerant gas leakage; Clogged capillary filter tube; Defective start relay or capacitor',
            basic_checks='Check if condenser coils behind fridge are warm or completely cold; Listen for humming clicks',
            suggested_solution='Perform nitrogen leak test, gas recharge and replace copper dryer filter.',
            severity='HIGH'
        )
        p4 = Problem(
            id=4, category_id=4, symptom='TV display is black but audio and sound are working',
            description='Sound from channels/streaming is clear, power LED on, but picture is pitch black.',
            possible_causes='Burned out LED backlight strips; Faulty backlight inverter board; T-Con board power failure',
            basic_checks='Shine a smartphone flashlight closely at the screen; if dim ghost images are visible, the panel is fine and backlights are dead',
            suggested_solution='Replace complete LED backlight strip array with authentic aluminum heatsink bars.',
            severity='HIGH'
        )
        db.session.add_all([p1, p2, p3, p4])
        db.session.commit()

        sol1 = Solution(id=1, problem_id=1, title='Inlet Solenoid Valve Replacement & Filter Flush', diy_guide='Turn off wall tap, unscrew inlet hose, remove blue mesh filter with pliers, rinse under running water.', estimated_parts_cost=950.00, estimated_labor_cost=450.00, requires_technician=True)
        sol2 = Solution(id=2, problem_id=2, title='Shock Absorber & Damper Refresh', diy_guide='Inspect 4 corner dampers. If oily fluid leaked, replacement is required.', estimated_parts_cost=1400.00, estimated_labor_cost=600.00, requires_technician=True)
        sol3 = Solution(id=3, problem_id=3, title='R600a Refrigerant Leak Rectification & Recharge', diy_guide='Requires vacuum pump, manifold gauges, and factory spec refrigerant charge.', estimated_parts_cost=1800.00, estimated_labor_cost=900.00, requires_technician=True)
        sol4 = Solution(id=4, problem_id=4, title='Full LED Array Replacement', diy_guide='Requires panel suction lifters, static-safe cleanroom mat, and backlight strip testing unit.', estimated_parts_cost=2200.00, estimated_labor_cost=800.00, requires_technician=True)
        db.session.add_all([sol1, sol2, sol3, sol4])

        # 8. Service Areas
        sa1 = ServiceArea(technician_id=1, area_name='Governorpet', pincode='520002', city='Vijayawada')
        sa2 = ServiceArea(technician_id=1, area_name='Benz Circle', pincode='520010', city='Vijayawada')
        sa3 = ServiceArea(technician_id=1, area_name='Labbipet', pincode='520010', city='Vijayawada')
        sa4 = ServiceArea(technician_id=2, area_name='Moghalrajpuram', pincode='520010', city='Vijayawada')
        sa5 = ServiceArea(technician_id=2, area_name='Benz Circle', pincode='520010', city='Vijayawada')
        sa6 = ServiceArea(technician_id=3, area_name='Suryaraopet', pincode='520002', city='Vijayawada')
        sa7 = ServiceArea(technician_id=4, area_name='Bhavanipuram', pincode='520012', city='Vijayawada')
        db.session.add_all([sa1, sa2, sa3, sa4, sa5, sa6, sa7])

        # 9. Verifications
        v1 = TechnicianVerification(technician_id=1, id_type='AADHAAR', id_number='XXXXXXXX4912', status='VERIFIED', verified_by=1, notes='Verified with ITI certificate.')
        v2 = TechnicianVerification(technician_id=2, id_type='AADHAAR', id_number='XXXXXXXX8821', status='VERIFIED', verified_by=1, notes='HVAC Certified professional.')
        v3 = TechnicianVerification(technician_id=3, id_type='PAN', id_number='ABCDE1234F', status='VERIFIED', verified_by=1, notes='Electronics Diploma verified.')
        v4 = TechnicianVerification(technician_id=4, id_type='AADHAAR', id_number='XXXXXXXX1122', status='VERIFIED', verified_by=1, notes='Kitchen appliance certified.')
        db.session.add_all([v1, v2, v3, v4])

        # 10. Bookings
        today = date.today()
        b1 = Booking(
            id='BK-1001', customer_id=1, technician_id=1, device_category='Washing Machine',
            device_brand='LG', device_model='Smart Inverter 7.0 kg',
            problem_description='Washing machine is ON but water is not coming inside',
            booking_date=today, time_slot='MORNING',
            customer_address='Flat 402, Sri Krishna Heights, Benz Circle', customer_area='Benz Circle',
            customer_pincode='520010', customer_lat=16.5062, customer_lon=80.6480,
            booking_fee=0.00, status='INSPECTION_COMPLETED'
        )
        b2 = Booking(
            id='BK-1002', customer_id=1, technician_id=2, device_category='Refrigerator',
            device_brand='Samsung', device_model='RT28 Inverter Frost Free',
            problem_description='Cooling is very low in bottom compartment',
            booking_date=today - timedelta(days=12), time_slot='AFTERNOON',
            customer_address='Flat 402, Sri Krishna Heights, Benz Circle', customer_area='Benz Circle',
            customer_pincode='520010', customer_lat=16.5062, customer_lon=80.6480,
            booking_fee=0.00, status='COMPLETED'
        )
        b3 = Booking(
            id='BK-1003', customer_id=2, technician_id=3, device_category='Television',
            device_brand='Sony', device_model='Bravia 55 inch 4K',
            problem_description='Sound works but no display on screen',
            booking_date=today, time_slot='AFTERNOON',
            customer_address='Door 12-4-8, Opposite Stella College, Ring Road', customer_area='Ring Road',
            customer_pincode='520008', customer_lat=16.5180, customer_lon=80.6650,
            booking_fee=0.00, status='ACCEPTED'
        )
        b4 = Booking(
            id='BK-1004', customer_id=3, technician_id=4, device_category='Microwave Oven',
            device_brand='IFB', device_model='20L Convection 20SC2',
            problem_description='Sparks inside cavity during convection mode',
            booking_date=today - timedelta(days=2), time_slot='MORNING',
            customer_address='Plot 45, Auto Nagar 1st Cross, Patamata', customer_area='Patamata',
            customer_pincode='520007', customer_lat=16.4950, customer_lon=80.6550,
            booking_fee=0.00, status='REPAIR_DEFERRED'
        )
        db.session.add_all([b1, b2, b3, b4])
        db.session.commit()

        # Status History
        bsh1 = BookingStatusHistory(booking_id='BK-1001', from_status=None, to_status='BOOKED', changed_by_user_id=1, notes='Customer booked free inspection visit (₹0 Fee)')
        bsh2 = BookingStatusHistory(booking_id='BK-1001', from_status='BOOKED', to_status='ACCEPTED', changed_by_user_id=4, notes='Technician Ravi Kumar accepted booking')
        bsh3 = BookingStatusHistory(booking_id='BK-1001', from_status='ACCEPTED', to_status='ARRIVED', changed_by_user_id=4, notes='Technician arrived at Benz Circle doorstep')
        bsh4 = BookingStatusHistory(booking_id='BK-1001', from_status='ARRIVED', to_status='INSPECTION_COMPLETED', changed_by_user_id=4, notes='Doorstep inspection complete; estimate ready')
        db.session.add_all([bsh1, bsh2, bsh3, bsh4])

        # 11. Inspections
        ins1 = Inspection(
            id=1, booking_id='BK-1001', technician_id=1,
            diagnosed_problem='Defective Dual Inlet Solenoid Valve Coil',
            root_cause='Voltage reaches valve terminals but secondary coil has open-circuit impedance.',
            required_parts='Genuine LG Dual Solenoid Water Valve Unit',
            labor_details='Chassis disassembly, old valve extraction, line flushing, pressure test',
            inspection_fee=199.00, notes='Recommended adding an inline sediment pre-filter.', status='COMPLETED'
        )
        ins2 = Inspection(
            id=2, booking_id='BK-1002', technician_id=2,
            diagnosed_problem='Defrost Heater & Bimetal Thermostat Failure',
            root_cause='Bimetal thermostat stuck open, preventing auto defrost cycle.',
            required_parts='Samsung Defrost Bimetal Thermostat Sensor & 160W Heater Glass Tube',
            labor_details='Evaporator defrosting, sensor replacement, thermal fuse check',
            inspection_fee=199.00, notes='Temperature stabilized at -18C freezer and +3C cabin.', status='COMPLETED'
        )
        ins3 = Inspection(
            id=3, booking_id='BK-1004', technician_id=4,
            diagnosed_problem='Burned Mica Waveguide Sheet',
            root_cause='Grease splatters caused electrical arcing on mica plate.',
            required_parts='Universal Mica Sheet Shield',
            labor_details='Burned sheet removal, flange degreasing, new sheet cutting',
            inspection_fee=199.00, notes='Customer opted to defer repair.', status='COMPLETED'
        )
        db.session.add_all([ins1, ins2, ins3])
        db.session.commit()

        # 12. Estimates & Items
        est1 = Estimate(
            id=1, booking_id='BK-1001', inspection_id=1,
            parts_cost=950.00, labor_cost=450.00, inspection_fee=199.00, total_amount=1599.00,
            decision='PENDING', decision_notes='Waiting for customer approval'
        )
        est2 = Estimate(
            id=2, booking_id='BK-1002', inspection_id=2,
            parts_cost=1400.00, labor_cost=600.00, inspection_fee=199.00, total_amount=2199.00,
            decision='APPROVED', decision_notes='Customer approved repair'
        )
        est3 = Estimate(
            id=3, booking_id='BK-1004', inspection_id=3,
            parts_cost=350.00, labor_cost=300.00, inspection_fee=199.00, total_amount=849.00,
            decision='DEFERRED', decision_notes='Customer chose Repair Later; paid only ₹199 inspection fee'
        )
        db.session.add_all([est1, est2, est3])
        db.session.commit()

        ei1 = EstimateItem(estimate_id=1, item_type='PART', description='LG Dual Solenoid Valve Unit', quantity=1, unit_price=950.00, total_price=950.00)
        ei2 = EstimateItem(estimate_id=1, item_type='LABOR', description='Disassembly, Replacement & Pressure Test', quantity=1, unit_price=450.00, total_price=450.00)
        ei3 = EstimateItem(estimate_id=1, item_type='INSPECTION', description='Doorstep Inspection Fee', quantity=1, unit_price=199.00, total_price=199.00)
        db.session.add_all([ei1, ei2, ei3])

        # 13. Payments
        pay1 = Payment(
            id=1, booking_id='BK-1002', customer_id=1, amount=2199.00,
            payment_type='FULL_REPAIR', payment_method='UPI_SIMULATION', payment_status='COMPLETED',
            transaction_id='TXN-FC-984210', receipt_data='{"subtotal": 2000.0, "inspection_fee": 199.0, "total": 2199.0}'
        )
        pay2 = Payment(
            id=2, booking_id='BK-1004', customer_id=3, amount=199.00,
            payment_type='INSPECTION_ONLY', payment_method='CASH', payment_status='COMPLETED',
            transaction_id='TXN-FC-339102', receipt_data='{"subtotal": 0.0, "inspection_fee": 199.0, "total": 199.0}'
        )
        db.session.add_all([pay1, pay2])

        # 14. Reviews
        rev1 = Review(
            id=1, booking_id='BK-1002', customer_id=1, technician_id=2,
            rating=5, service_quality=5, behavior=5, timeliness=5,
            comment='Suresh Babu was extremely polite and diagnosed the defrost sensor quickly.',
            technician_rating_of_customer=5, technician_comment='Polite customer and clean working environment.'
        )
        db.session.add(rev1)

        # 15. Complaints
        cmp1 = Complaint(
            id='CMP-501', booking_id='BK-1002', customer_id=1, technician_id=2,
            category='OTHER', description='Need an official tax invoice copy for warranty record keeping.',
            is_warranty_claim=False, status='RESOLVED'
        )
        db.session.add(cmp1)

        cu1 = ComplaintUpdate(complaint_id='CMP-501', user_id=1, message='Customer requested digital invoice copy.', status_change='OPEN')
        cu2 = ComplaintUpdate(complaint_id='CMP-501', user_id=8, message='Operations admin verified payment and dispatched digital invoice receipt.', status_change='RESOLVED')
        db.session.add_all([cu1, cu2])

        # 16. Notifications
        n1 = Notification(user_id=1, title='Estimate Available for BK-1001', message='Technician Ravi Kumar submitted an estimate of ₹1,599 for your Washing Machine.', notification_type='ESTIMATE', link_url='/customer/estimates.html?id=BK-1001', is_read=False)
        n2 = Notification(user_id=4, title='Booking BK-1001 Inspection Completed', message='Inspection submitted for Vivek Kumar. Awaiting customer estimate decision.', notification_type='BOOKING', link_url='/technician/active-job.html?id=BK-1001', is_read=True)
        db.session.add_all([n1, n2])

        # 17. Reliability
        rel1 = Reliability(technician_id=1, rating=4.85, completed_jobs=342, no_shows=1, cancellations=3, response_rate=96.0, on_time_rate=94.0, reliability_score=92, warning_count=0, is_suspended=False)
        rel2 = Reliability(technician_id=2, rating=4.90, completed_jobs=480, no_shows=0, cancellations=1, response_rate=98.0, on_time_rate=96.0, reliability_score=97, warning_count=0, is_suspended=False)
        rel3 = Reliability(technician_id=3, rating=4.70, completed_jobs=185, no_shows=2, cancellations=5, response_rate=92.0, on_time_rate=90.0, reliability_score=86, warning_count=0, is_suspended=False)
        rel4 = Reliability(technician_id=4, rating=4.92, completed_jobs=290, no_shows=0, cancellations=0, response_rate=99.0, on_time_rate=98.0, reliability_score=98, warning_count=0, is_suspended=False)
        db.session.add_all([rel1, rel2, rel3, rel4])

        # 18. Repair Records (30-day warranty)
        rr1 = RepairRecord(
            id=1, booking_id='BK-1002', customer_id=1, technician_id=2,
            device_category='Refrigerator', device_model='Samsung RT28 Frost Free',
            problem_fixed='Defrost heater & bimetal sensor replacement',
            parts_replaced='Samsung Sensor DA47-00243K & Heater Tube',
            total_amount=2199.00,
            completed_at=datetime.utcnow() - timedelta(days=12),
            warranty_valid_until=today + timedelta(days=18),
            is_repeat_reported=False
        )
        db.session.add(rr1)

        db.session.commit()
        print("SQLAlchemy database seeded successfully!")


if __name__ == '__main__':
    print("Starting FixConnect database initialization...")
    init_database()
    print("FixConnect database initialization completed.")
