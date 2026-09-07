/**
 * FIXCONNECT - Comprehensive Frontend Mock Data Store
 * Structured for production realism and seamless transition to backend/DB in later phases.
 * ZERO external API dependencies.
 */

window.FC_MOCK_DATA = {
  // 1. Current Logged In Mock Users for Demo
  currentUser: {
    customer: {
      id: 'cust-101',
      name: 'Vivek Kumar',
      email: 'vivek@fixconnect.local',
      phone: '+91 98480 22334',
      address: 'Flat 402, Sri Krishna Heights, Benz Circle',
      city: 'Vijayawada',
      state: 'Andhra Pradesh',
      district: 'Krishna',
      area: 'Benz Circle',
      pincode: '520010',
      avatar: 'https://images.unsplash.com/photo-1535713875002-d1d0cf377fde?w=150&auto=format&fit=crop&q=80',
      registeredDate: '2026-01-15'
    },
    technician: {
      id: 'tech-1',
      name: 'Ravi Kumar',
      email: 'ravi.kumar@fixconnect.pro',
      phone: '+91 98490 55667',
      specialty: 'Washing Machine Specialist',
      experienceYears: 8,
      rating: 4.8,
      reviewsCount: 168,
      completedJobs: 342,
      responseRate: 96,
      onTimeRate: 94,
      noShows: 1,
      reliabilityScore: 92,
      inspectionFee: 199,
      isVerified: true,
      status: 'Active',
      availability: 'Available',
      location: 'Governorpet, Vijayawada',
      serviceAreas: ['Governorpet', 'Moghalrajpuram', 'Benz Circle', 'Labbipet', 'Suryaraopet'],
      servicePincodes: ['520001', '520002', '520010', '520003'],
      expertise: ['Washing Machine', 'Microwave Oven'],
      avatar: 'https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=150&auto=format&fit=crop&q=80'
    },
    admin: {
      id: 'admin-01',
      name: 'FixConnect Operations Admin',
      email: 'admin@fixconnect.com',
      role: 'Super Administrator'
    }
  },

  // 2. Device Knowledge Base & Taxonomy
  deviceCategories: [
    {
      id: 'washing-machine',
      name: 'Washing Machine',
      icon: 'bi-droplet-half',
      description: 'Front load, top load, semi-automatic & fully automatic machines',
      popularBrands: ['Samsung', 'LG', 'Whirlpool', 'IFB', 'Bosch', 'Godrej', 'Haier'],
      commonProblems: [
        {
          id: 'wm-p1',
          name: 'Water Not Entering',
          symptom: 'Machine is ON but water is not coming inside the drum',
          possibleCauses: ['Inlet valve clogged or defective', 'Water inlet hose kinked', 'Water supply pressure low', 'Filter mesh blocked'],
          basicChecks: ['Check main water tap is open and pressure is adequate', 'Inspect inlet pipe for twists or kinks', 'Clean the inlet filter mesh behind machine'],
          severity: 'Medium',
          technicianRecommended: true
        },
        {
          id: 'wm-p2',
          name: 'Water Not Draining',
          symptom: 'Water stays inside drum after wash cycle, machine beeps',
          possibleCauses: ['Drain pump jammed by debris/coins', 'Drain hose blocked or positioned too high', 'Faulty drain valve'],
          basicChecks: ['Inspect bottom drain filter for trapped coins or pins', 'Ensure drain hose is not squeezed'],
          severity: 'Medium',
          technicianRecommended: true
        },
        {
          id: 'wm-p3',
          name: 'Severe Vibration or Noise During Spin',
          symptom: 'Loud banging noise or violent shaking during spin cycle',
          possibleCauses: ['Shock absorbers worn out', 'Drum bearing failure', 'Unbalanced load or uneven leveling legs'],
          basicChecks: ['Ensure all 4 leveling feet rest firmly on floor', 'Check if clothing load is distributed evenly'],
          severity: 'High',
          technicianRecommended: true
        },
        {
          id: 'wm-p4',
          name: 'Machine Not Turning ON',
          symptom: 'No display lights or power response when power switch is pressed',
          possibleCauses: ['PCB power supply failure', 'Door latch safety interlock failure', 'Blown fuse or faulty wall socket'],
          basicChecks: ['Test wall socket with another appliance (lamp or charger)', 'Ensure door clicks firmly shut'],
          severity: 'High',
          technicianRecommended: true
        }
      ]
    },
    {
      id: 'refrigerator',
      name: 'Refrigerator',
      icon: 'bi-snow',
      description: 'Single door, double door, side-by-side & inverter frost-free fridges',
      popularBrands: ['LG', 'Samsung', 'Whirlpool', 'Haier', 'Godrej', 'Panasonic'],
      commonProblems: [
        {
          id: 'ref-p1',
          name: 'Not Cooling (Compressor Running)',
          symptom: 'Inside fridge is warm though light turns on and faint motor sound is heard',
          possibleCauses: ['Refrigerant gas leak', 'Condenser fan motor failure', 'Defrost timer or thermistor failure'],
          basicChecks: ['Check thermostat dial setting', 'Ensure fridge is 4 inches away from wall for ventilation'],
          severity: 'High',
          technicianRecommended: true
        },
        {
          id: 'ref-p2',
          name: 'Water Leaking on Floor',
          symptom: 'Puddle of water forms underneath or inside crisper drawers',
          possibleCauses: ['Defrost drain tube clogged with food particles', 'Drain pan cracked or overflowed'],
          basicChecks: ['Inspect interior drain hole behind vegetable tray'],
          severity: 'Low',
          technicianRecommended: true
        }
      ]
    },
    {
      id: 'air-conditioner',
      name: 'Air Conditioner',
      icon: 'bi-wind',
      description: 'Split AC, Window AC, Inverter AC & cassette units',
      popularBrands: ['Daikin', 'Voltas', 'Blue Star', 'Hitachi', 'Carrier', 'LG', 'Mitsubishi'],
      commonProblems: [
        {
          id: 'ac-p1',
          name: 'Air Flow Warm (No Cooling)',
          symptom: 'Fan blows air but no chilling or cold temperature drop',
          possibleCauses: ['Gas leakage in copper coil', 'Compressor capacitor faulty', 'Outdoor condenser choked with dust'],
          basicChecks: ['Set remote to Cool mode at 24°C', 'Wash air filters if heavily choked'],
          severity: 'High',
          technicianRecommended: true
        }
      ]
    },
    {
      id: 'television',
      name: 'Television',
      icon: 'bi-tv',
      description: 'LED, OLED, QLED, Smart TVs and 4K displays',
      popularBrands: ['Sony', 'Samsung', 'LG', 'Mi', 'OnePlus', 'TCL', 'Vu'],
      commonProblems: [
        {
          id: 'tv-p1',
          name: 'Sound Working, Screen Black',
          symptom: 'Audio plays clearly but screen remains pitch black',
          possibleCauses: ['Backlight LED strips blown', 'T-Con board failure', 'Inverter board power issue'],
          basicChecks: ['Shine mobile flashlight at close range into screen to check for faint ghostly image'],
          severity: 'High',
          technicianRecommended: true
        }
      ]
    },
    {
      id: 'microwave',
      name: 'Microwave',
      icon: 'bi-box-seam',
      description: 'Solo, Grill, and Convection microwave ovens',
      popularBrands: ['LG', 'IFB', 'Samsung', 'Bajaj', 'Panasonic', 'Morphy Richards'],
      commonProblems: [
        {
          id: 'mw-p1',
          name: 'Plate Rotates But Not Heating',
          symptom: 'Timer counts down, turntable turns, but food remains cold',
          possibleCauses: ['Magnetron burned out', 'High voltage diode/capacitor shorted', 'Thermal cut-off open'],
          basicChecks: ['Verify container used is microwave safe with water test'],
          severity: 'High',
          technicianRecommended: true
        }
      ]
    },
    {
      id: 'laptop',
      name: 'Laptop',
      icon: 'bi-laptop',
      description: 'Gaming laptops, ultrabooks, MacBooks and commercial workstations',
      popularBrands: ['Dell', 'HP', 'Lenovo', 'Apple', 'Asus', 'Acer', 'MSI'],
      commonProblems: [
        {
          id: 'lp-p1',
          name: 'Overheating & Sudden Shutdown',
          symptom: 'Laptop fan makes loud buzzing noise and machine switches off during use',
          possibleCauses: ['Thermal paste dried up', 'Heat sink fins choked with dust', 'Exhaust fan failure'],
          basicChecks: ['Ensure vents are not blocked by bedsheets or cushions'],
          severity: 'Medium',
          technicianRecommended: true
        }
      ]
    },
    {
      id: 'computer',
      name: 'Desktop PC',
      icon: 'bi-display',
      description: 'Custom desktop towers, All-in-Ones, and mini PCs',
      popularBrands: ['Custom Build', 'HP', 'Dell', 'Lenovo', 'Apple iMac'],
      commonProblems: [
        {
          id: 'pc-p1',
          name: 'PC Power On, No Display Signal',
          symptom: 'Fans and LEDs turn on, but monitor says "No Signal"',
          possibleCauses: ['RAM contact oxidation', 'Graphics card not seating properly', 'CMOS battery dead'],
          basicChecks: ['Reseat HDMI/DisplayPort cable on GPU (not motherboard port)'],
          severity: 'Medium',
          technicianRecommended: true
        }
      ]
    },
    {
      id: 'mobile',
      name: 'Mobile & Tablet',
      icon: 'bi-phone',
      description: 'Smartphones, iPhones, iPads, and Android tablets',
      popularBrands: ['Apple', 'Samsung', 'OnePlus', 'Xiaomi', 'Vivo', 'Oppo', 'Realme'],
      commonProblems: [
        {
          id: 'mb-p1',
          name: 'Fast Battery Drain & Swelling',
          symptom: 'Battery drops from 80% to 20% in an hour or screen is lifting',
          possibleCauses: ['Lithium-ion battery degradation', 'Charging IC leakage', 'Background malware'],
          basicChecks: ['Check Battery Health % in Settings'],
          severity: 'Critical',
          technicianRecommended: true
        }
      ]
    },
    {
      id: 'printer',
      name: 'Printer',
      icon: 'bi-printer',
      description: 'Inkjet, laser, ink tank and thermal all-in-one printers',
      popularBrands: ['HP', 'Canon', 'Epson', 'Brother'],
      commonProblems: [
        {
          id: 'pr-p1',
          name: 'Paper Jam & Roller Slipping',
          symptom: 'Sheets get crumpled midway or feeder makes grinding sound without pulling paper',
          possibleCauses: ['Pickup rollers worn smooth or dusty', 'Paper feed sensor obstruction'],
          basicChecks: ['Remove paper tray, check for torn paper scraps'],
          severity: 'Low',
          technicianRecommended: true
        }
      ]
    },
    {
      id: 'kitchen-appliances',
      name: 'Kitchen Appliances',
      icon: 'bi-cup-hot',
      description: 'Mixer grinders, induction cooktops, water purifiers, chimneys',
      popularBrands: ['Prestige', 'Philips', 'Preethi', 'Kent', 'Aquaguard', 'Faber'],
      commonProblems: [
        {
          id: 'ka-p1',
          name: 'Induction Cooktop E0 Error / Not Heating',
          symptom: 'Appliance beeps continuously with E0 error when pan is placed',
          possibleCauses: ['IGBT module failure', 'Current sensor resistor open', 'Coil thermocouple loose'],
          basicChecks: ['Ensure induction-compatible base cookware is used'],
          severity: 'Medium',
          technicianRecommended: true
        }
      ]
    }
  ],

  // 3. Recommended Technicians List (City: Vijayawada Metro Region)
  technicians: [
    {
      id: 'tech-1',
      name: 'Ravi Kumar',
      title: 'Washing Machine Specialist',
      specialty: 'Washing Machine',
      distance: 2.3,
      rating: 4.8,
      reviewsCount: 168,
      experience: '8 Years',
      completedJobs: 342,
      responseRate: 96,
      onTimeRate: 94,
      noShows: 1,
      reliabilityScore: 92,
      inspectionFee: 199,
      isVerified: true,
      availability: 'Available',
      location: 'Governorpet, Vijayawada',
      mapCoords: { x: 48, y: 44 }, // coordinates on our 100x100 mock map
      serviceAreas: ['Governorpet', 'Moghalrajpuram', 'Benz Circle', 'Labbipet'],
      avatar: 'https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=150&auto=format&fit=crop&q=80',
      bio: 'Certified appliance technician with 8+ years specializing in Bosch, IFB, Samsung, and LG front and top-loading washing machines. Quick diagnosis guaranteed.',
      certifications: ['Certified Appliance Service Engineer (NSDC)', 'LG Authorized Training 2022'],
      badge: 'Top Rated Pro'
    },
    {
      id: 'tech-2',
      name: 'Suresh Babu',
      title: 'Refrigerator & AC Expert',
      specialty: 'Refrigerator',
      distance: 4.8,
      rating: 4.5,
      reviewsCount: 114,
      experience: '6 Years',
      completedJobs: 289,
      responseRate: 92,
      onTimeRate: 91,
      noShows: 2,
      reliabilityScore: 88,
      inspectionFee: 199,
      isVerified: true,
      availability: 'Available',
      location: 'Auto Nagar, Vijayawada',
      mapCoords: { x: 65, y: 55 },
      serviceAreas: ['Auto Nagar', 'Patamata', 'Kanuru', 'Poranki'],
      avatar: 'https://images.unsplash.com/photo-1500648767791-00dcc994a43e?w=150&auto=format&fit=crop&q=80',
      bio: 'HVAC and refrigeration specialist. Expert in gas recharging, compressor overhauls, and inverter circuit troubleshooting.',
      certifications: ['HVAC Level 2 Certified', 'Hydrocarbon Refrigerant Safety Certification'],
      badge: 'Fast Responder'
    },
    {
      id: 'tech-3',
      name: 'Imran Khan',
      title: 'Television & Display Engineer',
      specialty: 'Television',
      distance: 7.1,
      rating: 4.3,
      reviewsCount: 92,
      experience: '5 Years',
      completedJobs: 195,
      responseRate: 88,
      onTimeRate: 89,
      noShows: 3,
      reliabilityScore: 82,
      inspectionFee: 199,
      isVerified: true,
      availability: 'Busy (Next: 4 PM)',
      location: 'One Town, Vijayawada',
      mapCoords: { x: 32, y: 68 },
      serviceAreas: ['One Town', 'Bhavanipuram', 'Kabela', 'Vidyadharapuram'],
      avatar: 'https://images.unsplash.com/photo-1472099645785-5658abf4ff4e?w=150&auto=format&fit=crop&q=80',
      bio: 'Specialist in 4K LED backlight repair, panel bonding, motherboard chip-level repair, and smart TV motherboard swaps.',
      certifications: ['Display Panel Repair Specialist', 'Electronics Diploma'],
      badge: 'Display Pro'
    },
    {
      id: 'tech-4',
      name: 'Priya Sharma',
      title: 'Laptop & Computer Specialist',
      specialty: 'Laptop',
      distance: 3.2,
      rating: 4.9,
      reviewsCount: 220,
      experience: '9 Years',
      completedJobs: 410,
      responseRate: 97,
      onTimeRate: 98,
      noShows: 0,
      reliabilityScore: 97,
      inspectionFee: 199,
      isVerified: true,
      availability: 'Available',
      location: 'Benz Circle, Vijayawada',
      mapCoords: { x: 58, y: 38 },
      serviceAreas: ['Benz Circle', 'Gunadala', 'Ring Road', 'Moghalrajpuram'],
      avatar: 'https://images.unsplash.com/photo-1573496359142-b8d87734a5a2?w=150&auto=format&fit=crop&q=80',
      bio: 'B.Tech in Computer Engineering. 9 years hands-on in BGA chip reballing, motherboard liquid damage repair, and Apple MacBook logic boards.',
      certifications: ['CompTIA A+', 'Apple Certified Mac Technician (ACMT)'],
      badge: 'Reliability Champion'
    },
    {
      id: 'tech-5',
      name: 'Rajesh Varma',
      title: 'Microwave & Kitchen Appliance Pro',
      specialty: 'Microwave',
      distance: 5.5,
      rating: 4.7,
      reviewsCount: 130,
      experience: '7 Years',
      completedJobs: 215,
      responseRate: 95,
      onTimeRate: 93,
      noShows: 1,
      reliabilityScore: 91,
      inspectionFee: 199,
      isVerified: true,
      availability: 'Available',
      location: 'Satyanarayanapuram, Vijayawada',
      mapCoords: { x: 42, y: 30 },
      serviceAreas: ['Satyanarayanapuram', 'Gandhi Nagar', 'SN Puram'],
      avatar: 'https://images.unsplash.com/photo-1519085360753-af0119f7cbe7?w=150&auto=format&fit=crop&q=80',
      bio: 'Specialist in magnetron replacement, diode testing, and induction cooktop IGBT power module repairs.',
      certifications: ['Kitchen Tech Certification', 'Electrical Safety Certificate'],
      badge: 'Verified Specialist'
    },
    {
      id: 'tech-6',
      name: 'Karthik Reddy',
      title: 'Mobile & Tablet Specialist',
      specialty: 'Mobile',
      distance: 6.0,
      rating: 4.6,
      reviewsCount: 145,
      experience: '5 Years',
      completedJobs: 320,
      responseRate: 94,
      onTimeRate: 92,
      noShows: 1,
      reliabilityScore: 89,
      inspectionFee: 199,
      isVerified: true,
      availability: 'Available',
      location: 'Enikepadu, Vijayawada',
      mapCoords: { x: 74, y: 42 },
      serviceAreas: ['Enikepadu', 'Prasadampadu', 'Gannavaram'],
      avatar: 'https://images.unsplash.com/photo-1506794778202-cad84cf45f1d?w=150&auto=format&fit=crop&q=80',
      bio: 'Expert in OLED screen replacement, charging port desoldering, and battery replacements.',
      certifications: ['Smartphone Hardware Expert', 'ESD Safety Qualified'],
      badge: 'Mobile Pro'
    }
  ],

  // 4. Initial Realistic Bookings Store
  bookings: [
    {
      id: 'BK-8021',
      customerId: 'cust-101',
      customerName: 'Vivek Kumar',
      customerPhone: '+91 98480 22334',
      customerAddress: 'Flat 402, Sri Krishna Heights, Benz Circle, Vijayawada',
      technicianId: 'tech-1',
      technicianName: 'Ravi Kumar',
      technicianPhone: '+91 98490 55667',
      technicianAvatar: 'https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=150&auto=format&fit=crop&q=80',
      category: 'Washing Machine',
      deviceModel: 'Samsung Front Load 7.5kg Inverter',
      problem: 'Washing machine is ON but water is not coming inside',
      bookingDate: '2026-09-05',
      timeSlot: '02:00 PM - 04:00 PM',
      bookingFee: 0, // CRITICAL: ₹0 Booking Fee
      status: 'estimate_given', // Progression state
      statusText: 'Estimate Given - Waiting for Approval',
      timeline: [
        { stage: 'booked', label: 'Booked', date: '05 Sep 2026, 09:15 AM', completed: true },
        { stage: 'accepted', label: 'Accepted', date: '05 Sep 2026, 09:30 AM', completed: true },
        { stage: 'ontheway', label: 'On the Way', date: '05 Sep 2026, 01:30 PM', completed: true },
        { stage: 'arrived', label: 'Arrived', date: '05 Sep 2026, 02:05 PM', completed: true },
        { stage: 'inspection', label: 'Inspection', date: '05 Sep 2026, 02:15 PM', completed: true },
        { stage: 'estimate_given', label: 'Estimate Given', date: '05 Sep 2026, 02:35 PM', completed: true },
        { stage: 'approval', label: 'Waiting Approval', date: 'Pending Customer Action', completed: false, current: true },
        { stage: 'repair_approved', label: 'Repair Approved', date: 'Upcoming', completed: false },
        { stage: 'in_progress', label: 'Repair in Progress', date: 'Upcoming', completed: false },
        { stage: 'completed', label: 'Completed', date: 'Upcoming', completed: false }
      ],
      inspection: {
        completedAt: '05 Sep 2026, 02:35 PM',
        diagnosedProblem: 'Dual-port solenoid water inlet valve coil burned out',
        rootCause: 'Voltage surge coupled with hard water calcification inside valve chamber',
        requiredParts: ['Genuine Samsung Dual Inlet Solenoid Valve (DC62-00024M)', 'High pressure reinforced inlet mesh hose'],
        laborDetails: 'Valve disassembly, electrical harness continuity test, and calibration',
        notes: 'Drum, motor, and PCB board are in healthy working condition. Replacement of inlet valve will restore 100% functionality.'
      },
      estimate: {
        partsCost: 6000,
        laborCost: 3000,
        inspectionFee: 199,
        totalEstimate: 9000,
        currency: '₹',
        ruleNotice: 'Note: If you choose "Repair Later", you will only pay the ₹199 inspection fee.'
      },
      payment: {
        status: 'pending',
        inspectionFee: 199,
        repairAmount: 9000,
        method: null,
        transactionRef: null,
        date: null
      }
    },
    {
      id: 'BK-8019',
      customerId: 'cust-102',
      customerName: 'Sneha Patel',
      customerPhone: '+91 97000 44551',
      customerAddress: 'House 12, Revenue Colony, Labbipet, Vijayawada',
      technicianId: 'tech-4',
      technicianName: 'Priya Sharma',
      technicianPhone: '+91 99123 88776',
      technicianAvatar: 'https://images.unsplash.com/photo-1573496359142-b8d87734a5a2?w=150&auto=format&fit=crop&q=80',
      category: 'Laptop',
      deviceModel: 'Dell XPS 15 9500',
      problem: 'Display flickering and sudden thermal throttle under load',
      bookingDate: '2026-09-05',
      timeSlot: '04:30 PM - 06:30 PM',
      bookingFee: 0,
      status: 'ontheway',
      statusText: 'Technician On The Way (ETA 25 mins)',
      timeline: [
        { stage: 'booked', label: 'Booked', date: '05 Sep 2026, 11:00 AM', completed: true },
        { stage: 'accepted', label: 'Accepted', date: '05 Sep 2026, 11:15 AM', completed: true },
        { stage: 'ontheway', label: 'On the Way', date: '05 Sep 2026, 03:45 PM', completed: true, current: true },
        { stage: 'arrived', label: 'Arrived', date: 'Upcoming', completed: false },
        { stage: 'inspection', label: 'Inspection', date: 'Upcoming', completed: false },
        { stage: 'estimate_given', label: 'Estimate Given', date: 'Upcoming', completed: false },
        { stage: 'approval', label: 'Waiting Approval', date: 'Upcoming', completed: false },
        { stage: 'repair_approved', label: 'Repair Approved', date: 'Upcoming', completed: false },
        { stage: 'in_progress', label: 'Repair in Progress', date: 'Upcoming', completed: false },
        { stage: 'completed', label: 'Completed', date: 'Upcoming', completed: false }
      ],
      payment: {
        status: 'pending',
        inspectionFee: 199,
        repairAmount: 0,
        method: null,
        transactionRef: null
      }
    },
    {
      id: 'BK-7992',
      customerId: 'cust-101',
      customerName: 'Vivek Kumar',
      customerPhone: '+91 98480 22334',
      customerAddress: 'Flat 402, Sri Krishna Heights, Benz Circle, Vijayawada',
      technicianId: 'tech-2',
      technicianName: 'Suresh Babu',
      technicianPhone: '+91 98490 55667',
      technicianAvatar: 'https://images.unsplash.com/photo-1500648767791-00dcc994a43e?w=150&auto=format&fit=crop&q=80',
      category: 'Refrigerator',
      deviceModel: 'LG Frost Free 340L Inverter',
      problem: 'Water leaking underneath crisper box & low cooling',
      bookingDate: '2026-08-10',
      timeSlot: '11:00 AM - 01:00 PM',
      bookingFee: 0,
      status: 'completed',
      statusText: 'Completed & Under 30-Day Warranty',
      warranty: {
        warrantyPeriodDays: 30,
        repairedDate: '2026-08-10',
        warrantyExpiry: '2026-09-09',
        isWarrantyActive: true,
        warrantyCoverage: 'Parts & Labor on Defrost Sensor & Evaporator Drain Tube'
      },
      payment: {
        status: 'paid',
        inspectionFee: 199,
        repairAmount: 4500,
        totalPaid: 4500,
        method: 'UPI (FixConnect Internal Pay)',
        transactionRef: 'TXN-FC-984218',
        paidDate: '10 Aug 2026, 01:15 PM'
      }
    },
    {
      id: 'BK-8030',
      customerId: 'cust-103',
      customerName: 'Ramesh Varma',
      customerPhone: '+91 98491 12345',
      customerAddress: 'Plot 45, High School Road, Patamata, Vijayawada',
      technicianId: 'tech-1',
      technicianName: 'Ravi Kumar',
      technicianPhone: '+91 98490 55667',
      technicianAvatar: 'https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=150&auto=format&fit=crop&q=80',
      category: 'Washing Machine',
      deviceModel: 'Whirlpool Royal Fully Automatic 6.5kg',
      problem: 'Loud grinding sound and drum won\'t spin during drain cycle',
      bookingDate: '2026-09-06',
      timeSlot: '10:00 AM - 12:00 PM',
      bookingFee: 0,
      status: 'booked',
      statusText: 'New Request - Pending Acceptance',
      distance: 3.4
    }
  ],

  // 5. Customer Complaints & Disputes
  complaints: [
    {
      id: 'CMP-2026-001',
      bookingId: 'BK-7992',
      customerId: 'cust-101',
      customerName: 'Vivek Kumar',
      technicianId: 'tech-2',
      technicianName: 'Suresh Babu',
      category: 'Same Problem Returned',
      severity: 'Medium',
      subject: 'Faint water drops still accumulating near vegetable tray',
      description: 'After 2 weeks of repair under BK-7992, small water droplets are pooling again under the crisper box. Requesting warranty inspection.',
      filedDate: '2026-08-28',
      status: 'In Investigation',
      statusClass: 'warning',
      adminResponse: 'We have assigned technician Suresh Babu for a free warranty re-visit scheduled for 06 Sep 2026 without any inspection charge.',
      resolution: null
    },
    {
      id: 'CMP-2026-002',
      bookingId: 'BK-7910',
      customerId: 'cust-104',
      customerName: 'Deepak Reddy',
      technicianId: 'tech-3',
      technicianName: 'Imran Khan',
      category: 'Technician Late',
      severity: 'Low',
      subject: 'Technician arrived 50 minutes after scheduled slot without advance alert',
      filedDate: '2026-08-15',
      status: 'Resolved',
      statusClass: 'success',
      adminResponse: 'Technician Imran Khan received an SLA warning on his profile and reliability score was adjusted from 85 to 82. Customer received apology credit.',
      resolution: 'Resolved with reliability penalty'
    }
  ],

  // 6. Real-world Notification Alerts
  notifications: [
    {
      id: 'notif-1',
      title: 'Estimate Ready for Approval',
      message: 'Technician Ravi Kumar provided an estimate of ₹9,000 for BK-8021 (Washing Machine). Review parts & labor details.',
      time: '15 minutes ago',
      type: 'estimate',
      icon: 'bi-file-earmark-text',
      read: false,
      link: '../customer/estimates.html'
    },
    {
      id: 'notif-2',
      title: 'Technician Arrived at Location',
      message: 'Ravi Kumar has arrived at your address for Washing Machine inspection.',
      time: '50 minutes ago',
      type: 'tracking',
      icon: 'bi-geo-alt',
      read: true,
      link: '../customer/track-booking.html?id=BK-8021'
    },
    {
      id: 'notif-3',
      title: 'Booking Accepted',
      message: 'Your booking BK-8021 has been accepted by Ravi Kumar. Scheduled visit: Today 02:00 PM.',
      time: '5 hours ago',
      type: 'booking',
      icon: 'bi-check-circle',
      read: true,
      link: '../customer/track-booking.html?id=BK-8021'
    },
    {
      id: 'notif-4',
      title: '30-Day Service Warranty Active',
      message: 'Repair for Refrigerator under BK-7992 is protected under FixConnect 30-day service warranty until 09 Sep 2026.',
      time: '2 weeks ago',
      type: 'warranty',
      icon: 'bi-shield-check',
      read: true,
      link: '../customer/repair-history.html'
    }
  ],

  // 7. Reviews & Ratings Store
  reviews: [
    {
      id: 'rev-1',
      technicianId: 'tech-1',
      customerName: 'Vivek Kumar',
      rating: 5,
      categories: { serviceQuality: 5, behavior: 5, timeliness: 4.8 },
      comment: 'Ravi arrived quickly, diagnosed the clogged inlet solenoid valve in 10 minutes, and explained the cost transparently.',
      date: '15 Aug 2026'
    },
    {
      id: 'rev-2',
      technicianId: 'tech-1',
      customerName: 'Ananya Rao',
      rating: 5,
      categories: { serviceQuality: 5, behavior: 5, timeliness: 5 },
      comment: 'Very professional. Had genuine spare parts with company packaging. Highly recommended for washing machines in Vijayawada.',
      date: '02 Aug 2026'
    },
    {
      id: 'rev-3',
      technicianId: 'tech-4',
      customerName: 'K. S. Narayana',
      rating: 5,
      categories: { serviceQuality: 5, behavior: 5, timeliness: 5 },
      comment: 'Priya fixed my laptop overheating issue on the spot. Replaced thermal paste and cleaned heat sink fins efficiently.',
      date: '28 Jul 2026'
    }
  ],

  // 8. Admin Platform Metrics
  platformMetrics: {
    totalCustomers: 1420,
    totalTechnicians: 185,
    activeBookings: 24,
    completedRepairs: 3410,
    pendingVerification: 8,
    openComplaints: 3,
    noShowsRecorded: 2,
    totalPlatformRevenue: 482500,
    avgReliabilityScore: 91.4,
    slaOnTimeRate: '95.2%'
  }
};
