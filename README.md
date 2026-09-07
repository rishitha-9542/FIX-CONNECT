# FixConnect - Smart Electronics Repair & Technician Booking Platform

**FixConnect** is a production-grade, multi-role electronics repair and technician booking platform built with Python (Flask), MySQL, and a modern responsive frontend.

---

## 🛑 Important Architectural Boundaries

- **Zero External API Keys**:
  - **No Google Maps API**: Location proximity and transit distance are calculated using a pure Python mathematical implementation of the **Haversine Formula**.
  - **No External Payment Gateways**: Internal simulated payments (Cash, UPI simulation, Card simulation) with automatic invoice receipt generation (`TXN-FC-...`).
  - **No External AI APIs**: Zero Gemini, OpenAI, or OpenRouter keys. AI/ML problem classification is strictly reserved for **Phase 3**.
  - **No Third-Party Auth / Firebase**: Native session-based authentication with secure password hashing (`PBKDF2/SHA256`).

---

## 🛠 Tech Stack

- **Backend**: Python 3.11, Flask 3.1, Flask-SQLAlchemy, Flask-CORS, Werkzeug Security, Pytest
- **Database**: MySQL 8.0+ (InnoDB, `utf8mb4_unicode_ci`) with automatic local SQLite fallback for testing and offline environments
- **Frontend**: HTML5, CSS3, JavaScript (ES6+), Bootstrap 5.3, Bootstrap Icons, Custom SVG vector charts and maps

---

## 📁 Project Structure

```
FIX CONNECT/
├── index.html                               # Landing Page (Hero, Categories, How It Works, Trust Badges)
├── README.md                                # Master project documentation
├── database/
│   ├── schema.sql                           # Full MySQL DDL script (25+ normalized tables)
│   ├── seed.sql                             # Realistic Vijayawada seed data script
│   └── init_db.py                           # Python database initialization and seed runner
├── backend/
│   ├── app.py                               # Flask Application Factory & static frontend server
│   ├── config.py                            # Environment configs, MySQL/SQLite URIs, SLAs, rules
│   ├── extensions.py                        # SQLAlchemy, CORS, PasswordHasher
│   ├── models/                              # Declarative SQLAlchemy ORM models
│   │   ├── __init__.py
│   │   ├── user.py                          # User, Customer, Technician, Admin, TechVerification
│   │   ├── device.py                        # DeviceCategory, Device, Problem, Solution, Skill
│   │   ├── location.py                      # ServiceArea, Location
│   │   ├── booking.py                       # Booking, BookingStatusHistory
│   │   ├── inspection.py                    # Inspection (Doorstep findings & ₹199 fee)
│   │   ├── estimate.py                      # Estimate, EstimateItem (Parts, Labor, Inspection)
│   │   ├── payment.py                       # Payment (Internal simulated payments)
│   │   ├── review.py                        # Review (Multi-criteria 5-star ratings)
│   │   ├── complaint.py                     # Complaint, ComplaintUpdate (8 dispute categories)
│   │   ├── notification.py                  # Notification (Database-driven event dispatch)
│   │   ├── reliability.py                   # Reliability scorecard, RepairRecord (30-day warranty)
│   │   └── activity_log.py                  # System activity audit logs
│   ├── services/                            # Core Business Logic Layer
│   │   ├── auth_service.py                  # Password hashing, user onboarding, RBAC
│   │   ├── location_service.py              # Pure Python Haversine formula & radius filtering
│   │   ├── recommendation_service.py        # Multi-factor algorithmic ranking engine
│   │   ├── booking_service.py               # Booking creation (₹0 fee), double-booking prevention, 10 stages
│   │   ├── inspection_service.py            # Inspection findings & root cause diagnosis
│   │   ├── estimate_service.py              # Estimate calculation, Approve vs Defer branches
│   │   ├── payment_service.py               # Simulated payments, invoice receipt generation
│   │   ├── earnings_service.py              # Technician earnings breakdown and statements
│   │   ├── failure_service.py               # No-shows, delays, reschedules, incident tickets
│   │   ├── reliability_service.py           # Reliability scoring, penalties (-15 on no-show), governance
│   │   ├── complaint_service.py             # Dispute filing, evidence logs, admin resolutions
│   │   ├── warranty_service.py              # 30-day service warranty validation for repeat issues
│   │   ├── review_service.py                # Review submission & technician aggregate updates
│   │   ├── notification_service.py          # Database notifications and unread counters
│   │   └── admin_service.py                 # Platform KPIs, technician verification workbench
│   ├── routes/                              # Modular Blueprint REST Endpoints (/api/...)
│   │   ├── auth_routes.py                   # /api/auth
│   │   ├── customer_routes.py               # /api/customer
│   │   ├── technician_routes.py             # /api/technician
│   │   ├── admin_routes.py                  # /api/admin
│   │   ├── booking_routes.py                # /api/bookings
│   │   ├── technician_search_routes.py      # /api/technicians
│   │   ├── location_routes.py               # /api/locations
│   │   ├── inspection_routes.py             # /api/inspections
│   │   ├── estimate_routes.py               # /api/estimates
│   │   ├── payment_routes.py                # /api/payments
│   │   ├── review_routes.py                 # /api/reviews
│   │   ├── complaint_routes.py              # /api/complaints
│   │   ├── notification_routes.py           # /api/notifications
│   │   └── reliability_routes.py            # /api/reliability
│   ├── middleware/                          # @login_required, @roles_required decorators
│   ├── validators/                          # Input validation & state transition table
│   └── utils/                               # Haversine distance, standard JSON responses, helpers
├── ai_ml/
│   └── README.md                            # Phase 3 reservation notice & taxonomy specs
├── tests/                                   # Pytest automated test suite (27 passing tests)
│   ├── conftest.py                          # In-memory test fixtures and test clients
│   ├── test_auth.py                         # Auth & RBAC access tests
│   ├── test_haversine.py                    # Haversine mathematical calculation tests
│   ├── test_recommendation.py               # Proximity queries & ranking tests
│   ├── test_booking_workflow.py             # ₹0 booking fee & 10-stage state machine tests
│   ├── test_inspections_estimates.py        # Inspection and Approve/Defer estimate tests
│   ├── test_payments.py                     # Simulated payment ledger tests
│   ├── test_reliability.py                  # No-show penalties and scoring tests
│   └── test_complaints_warranty.py          # 8 dispute categories and 30-day warranty tests
└── frontend/                                # Preserved Phase 1 responsive UI
    ├── css/                                 # main.css, components.css, dashboard.css, mock-map.css
    ├── js/                                  # api.js, appState.js, mockData.js, mockMap.js, mockCharts.js
    ├── auth/                                # 7 Authentication HTML pages
    ├── customer/                            # 17 Customer portal pages
    ├── technician/                          # 9 Technician portal pages
    └── admin/                               # 9 Admin management pages
```

---

## 🏗️ Build Instructions

### Prerequisites
- **Python**: 3.10, 3.11, or 3.12
- **Node.js**: 18.0.0+ & npm (for frontend assets)
- **Make / Docker**: Optional (for containerized builds)

### 1. Python Environment & Dependency Installation
Install production and development dependencies:
```bash
# Using pip
pip install -r requirements.txt

# Or using Poetry
poetry install
```

### 2. Frontend Asset Build & Packaging
Compile frontend assets and generate production client manifests:
```bash
# Using npm
npm install
npm run build

# Or directly using Node
node scripts/build.js
```

### 3. Build & Run Using Makefile
FixConnect includes a production `Makefile` with standard build targets:
```bash
make install     # Install Python and Node dependencies
make build       # Compile frontend assets and manifests
make test        # Run the full 400+ unit test suite
make run         # Start the production server on port 5000
```

### 4. Build & Run with Docker / Container
Build the containerized image and start the application with Docker:
```bash
# Build Docker image
docker build -t fixconnect:latest .

# Run Docker container
docker run -p 5000:5000 fixconnect:latest

# Or launch with docker-compose (app + MySQL 8.0)
docker-compose up --build
```

---

## ⚡ Quick Start Guide

### 1. Prerequisites
- Python 3.10 or higher
- MySQL Server (optional; if MySQL is not running, the application seamlessly uses local SQLite)

### 2. Database Setup
To initialize the database tables and populate seed data:
```bash
python database/init_db.py
```

If you wish to use MySQL directly:
1. Ensure MySQL is running on `localhost:3306`.
2. Configure credentials in environment variables (or defaults in `backend/config.py`):
   ```bash
   set MYSQL_USER=root
   set MYSQL_PASSWORD=your_password
   set MYSQL_DB=fixconnect_db
   ```
3. Run the init script:
   ```bash
   python database/init_db.py
   ```
   Or import directly using the MySQL CLI:
   ```bash
   mysql -u root -p < database/schema.sql
   mysql -u root -p fixconnect_db < database/seed.sql
   ```

### 3. Run Flask Application
Start the backend server on port 5000:
```bash
python backend/app.py
```
Open your browser to:
**`http://localhost:5000`**

The server serves both the REST API at `/api/...` and all frontend pages directly.

### 4. Run Automated Test Suite
Run the comprehensive pytest suite:
```bash
python -m pytest -v tests
```
All **27 unit and integration tests** will execute and pass.

---

## 🔑 Demo Credentials

Default demo accounts pre-seeded in the database:

| Role | Name | Email | Password |
| :--- | :--- | :--- | :--- |
| **Customer** | Vivek Kumar | `vivek@fixconnect.local` | `password123` |
| **Customer** | Priya Sharma | `priya.sharma@fixconnect.local` | `password123` |
| **Technician** | Ravi Kumar | `ravi.kumar@fixconnect.pro` | `password123` |
| **Technician** | Suresh Babu | `suresh.babu@fixconnect.pro` | `password123` |
| **Technician** | Imran Khan | `imran.khan@fixconnect.pro` | `password123` |
| **Admin** | Operations Admin | `admin@fixconnect.com` | `password123` |

---

## 📋 Core Business Rules Implemented

1. **Booking Fee is strictly ₹0.00**:
   - Customers can book a technician visit at zero upfront cost.
   - Verified in `BookingService.create_booking` and automated test `test_booking_creation_zero_fee`.
2. **Doorstep Inspection Fee is ₹199.00**:
   - The technician charges a standard ₹199 diagnostic fee.
   - If customer approves repair: inspection fee is integrated into the transparent itemized repair estimate.
   - If customer defers repair ("Repair Later"): status moves to `REPAIR_DEFERRED` and the customer pays **only the ₹199 inspection fee**.
3. **10-Stage Booking Workflow State Machine**:
   - `BOOKED` ➔ `ACCEPTED` ➔ `ON_THE_WAY` ➔ `ARRIVED` ➔ `INSPECTION_STARTED` ➔ `INSPECTION_COMPLETED` ➔ `ESTIMATE_GIVEN` ➔ `WAITING_FOR_APPROVAL` ➔ `REPAIR_APPROVED` ➔ `REPAIR_IN_PROGRESS` ➔ `COMPLETED`.
   - Invalid status transitions are strictly rejected with error details.
4. **Dynamic Reliability Engine**:
   - Formula: $\text{Base} = (\text{Rating} / 5) \times 30 + (\text{OnTime} \times 0.35) + (\text{Response} \times 0.35)$.
   - Deductions: **-15 points** per confirmed technician no-show.
   - Governance thresholds:
     - Score < 80: Automatic warning notification.
     - Score < 70: Placed under admin review queue.
     - Score < 60 or 3+ no-shows: Automatic account suspension (`is_suspended = True`).
5. **30-Day Service Warranty for Repeat Problems**:
   - Repairs are logged in `repair_records` with `warranty_valid_until = completed_at + 30 days`.
   - If the same problem reoccurs within 30 days, filing a repeat problem creates a high-priority warranty claim, waiving the inspection fee for the follow-up visit.
