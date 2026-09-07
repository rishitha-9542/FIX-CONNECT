"""
FIXCONNECT - Diagnostic Causes, Safe DIY Solutions & Trilingual Explanations
Maps problems to possible root causes and safe, non-hazardous DIY checks in
English, Telugu (తెలుగు), and Hindi (हिन्दी).
"""

# -------------------------------------------------------------
# 1. Root Causes (English Default)
# -------------------------------------------------------------
POSSIBLE_CAUSES_MAP = {
    'Water Inlet Problem': [
        'Water main or tap valve is shut or partially restricted',
        'Inlet mesh filter clogged with sediment, rust, or mineral scales',
        'Defective or burned-out dual-solenoid water inlet valve coil',
        'Household water supply pressure is lower than the minimum 0.5 bar threshold',
        'Inlet hose kinked, bent, or twisted behind the appliance'
    ],
    'Drainage Blockage': [
        'Lint, hair pins, or loose coins trapped in the bottom coin trap / drain filter',
        'Drain impeller pump jammed by foreign debris or worn motor windings',
        'Discharge drain hose bent, pinched, or elevated higher than 1 meter',
        'Internal pressure sensor hose clogged with soap residue'
    ],
    'Spin & Vibration Noise': [
        'Laundry load is severely unbalanced or clumped on one side of drum',
        'Machine is not resting on a level, solid surface or leveling feet are loose',
        'Worn-out hydraulic dampers / shock absorbers beneath drum chassis',
        'Fractured cast aluminum spider arm or rusted heavy-duty drum ball bearings'
    ],
    'Drum Not Rotating': [
        'Drive motor belt slipped off pulley, snapped, or stretched',
        'Drive motor carbon brushes completely worn down to copper wire',
        'Direct Drive Hall sensor / rotor magnet misalignment',
        'Motor start/run capacitor blown or drive controller triac failure'
    ],
    'Power / Machine Not Turning On': [
        'Main power wall socket fuse blown or circuit breaker tripped',
        'Appliance power cord damaged or loose internal terminal block',
        'Main control PCB power supply switch-mode transformer failure',
        'Door safety latch not engaging or microswitch contact burnt'
    ],
    'Door Lock / Latch Error': [
        'Thermal door lock PTC element burned or bi-metal latch stuck',
        'Door hinge sagging causing mechanical latch pin misalignment',
        'Front bezel latch hook cracked or snapped off',
        'Control board not receiving door-closed feedback signal'
    ],
    'Water Leaking From Bottom': [
        'Detergent dispenser drawer clogged with hardened soap powder',
        'Door rubber boot / bellows gasket torn, punctured, or unseated',
        'Drain pump filter cap O-ring degraded or cross-threaded',
        'Tub seam seal leaking or internal water hose perforated'
    ],
    'Program / PCB Error Code': [
        'Microcontroller detected pressure sensor frequency deviation (e.g. 1E/4E)',
        'Unbalanced spin detection cutoff triggered by heavy blanket load (UE/UB)',
        'Water heating NTC thermistor sensor reading out-of-range resistance (tE/HE)',
        'Main PCB logic memory corrupted or transient power surge spike'
    ],

    'No Cooling / Warm Cabin': [
        'Refrigerant gas (R134a or R600a) leak in evaporator or condenser copper tubing',
        'Compressor start relay (PTC) or overload protector failed to ignite motor',
        'Heavy dust and fluff coating the condenser coils beneath or behind the unit',
        'Evaporator circulation fan motor seized or blade broken',
        'Defective temperature thermostat or digital NTC cabin thermistor'
    ],
    'Compressor Continuous Running': [
        'Temperature setting set to maximum cold / continuous freeze mode',
        'Door magnetic gasket warped or torn, allowing warm ambient air to seep in',
        'Clogged capillary tube creating unequal refrigerant compression pressure',
        'Severe frost coating the cooling coils, insulating them from circulating air'
    ],
    'Excessive Frost & Ice Buildup': [
        'Defrost bimetal thermostat switch stuck open, preventing heater activation',
        'Radiant defrost heater quartz glass tube burned out',
        'Defrost timer or electronic control board defrost sequence stuck',
        'Freezer door not sealing tightly due to deformed magnetic gasket'
    ],
    'Water Leaking Inside Fridge': [
        'Defrost condensate drain hole clogged with ice, slime, or food particles',
        'Condensate collection tray above compressor cracked or misaligned',
        'High humidity condensation running down rear cabin interior wall',
        'Internal water dispenser tube loose or connector cracked'
    ],
    'Strange Humming / Clicking Noise': [
        'Compressor rubber mounting vibration grommets dry-rotted or hardened',
        'PTC relay attempting to start compressor and clicking off on overload',
        'Evaporator fan blade rubbing against accumulated ice ridge',
        'Condenser tube touching exterior metal cabinet wall'
    ],
    'Fridge Freezing Everything': [
        'Damper control door between freezer and fridge stuck wide open',
        'Refrigerator compartment temperature sensor defective',
        'Main PCB sensor circuit relay welded closed in cooling position',
        'Thermostat bulb capillary tube unseated from sensing pocket'
    ],
    'Power Failure / Dead Refrigerator': [
        'Wall outlet voltage surge or circuit breaker tripped',
        'Inverter PCB primary filter capacitor or surge fuse blown',
        'Power cord severed or internal junction wiring loose',
        'Internal thermal fuse on defrost circuit blown open'
    ],
    'Door Gasket / Seal Issue': [
        'Magnetic vinyl door gasket hardened, warped, or cracked with age',
        'Food syrup or grease buildup preventing airtight magnetic attraction',
        'Cabinet hinge spacer worn down causing door sag',
        'Uneven refrigerator tilt causing door to swing open'
    ],

    'AC Not Cooling / Warm Air': [
        'Refrigerant gas leak at flare nut joints or copper condenser coil',
        'Indoor unit air filters heavily packed with dust and pet hair',
        'Outdoor unit condenser fins completely blocked by dirt and debris',
        'Compressor run capacitor weak, bulging, or dead',
        'Thermostat remote setting set to Fan Mode or temperature too high'
    ],
    'Water Dripping / Indoor Leaking': [
        'Condensate drain tray outlet clogged with algae, mold, or dust sludge',
        'Drain pipe slope is insufficient, causing water backup into the room',
        'Low refrigerant gas causing evaporator coil freezing and subsequent melting overflow',
        'Indoor unit mounting bracket tilted incorrectly off level'
    ],
    'Foul Odor / Stinky Airflow': [
        'Mildew, fungal bacteria, and mold growing on wet evaporator coil fins',
        'Dead insect or rodent decomposing in the blower fan cavity',
        'Stagnant drain water standing inside the indoor drain pan',
        'External smoke or sewer gas drawn back through open drain line'
    ],
    'Outdoor Fan / Compressor Not Starting': [
        'Dual motor run capacitor failed (open circuit or low microfarad capacitance)',
        'Outdoor unit contactor switch points burned or insect infested',
        'Inverter IPM (Intelligent Power Module) drive transistor shorted',
        'Compressor thermal overload protector tripped due to extreme ambient heat'
    ],
    'Remote Control / Sensor Not Responding': [
        'Remote control AAA batteries flat or terminal springs corroded',
        'Indoor unit infrared (IR) receiver board defective or wire harness disconnected',
        'Remote transmitter IR LED diode cracked or faulty solder joint',
        'Display sensor PCB moisture damage from humidity'
    ],
    'High Power Tripping / MCB Trip': [
        'Compressor motor winding shorted to ground / copper enamel breakdown',
        'Outdoor condenser fan motor seized and drawing excessive locked-rotor current',
        'Power supply wire insulation chafed against sharp metal chassis',
        'Defective miniature circuit breaker (MCB) with degraded thermal trip mechanism'
    ],
    'Loud Rattling / Vibration Noise': [
        'Indoor cross-flow blower wheel unseated or bearing rubber sleeve dry',
        'Outdoor unit wall bracket bolts loose or rubber isolation pads missing',
        'Foreign object or tree leaves caught inside outdoor fan blades',
        'Copper suction line vibrating directly against outer compressor casing'
    ],
    'Ice Formation on Evaporator Coils': [
        'Severely restricted airflow due to choked filters or dirty blower fan wheel',
        'Low refrigerant pressure creating freezing temperatures across front coils',
        'Blower fan motor running at abnormally low speed or stalling',
        'Capillary tube or expansion valve partially clogged'
    ],

    'Black Screen With Audio Working': [
        'One or more LED backlight strips failed or burned open in the display array',
        'Constant-current LED backlight driver inverter board power failure',
        'T-Con (Timing Controller) board missing 12V VGL/VGH panel drive voltages',
        'Loose or oxidized LVDS ribbon cable connecting motherboard to panel'
    ],
    'No Power / Standby Red Light Only': [
        'Switch Mode Power Supply (SMPS) secondary electrolytic capacitors bulged or leaking',
        'Main motherboard system-on-chip (SoC) firmware bootloader corrupted',
        'Power supply standby 5V rail active but 12V/24V power-on signal missing',
        'Lightning or grid voltage surge blew primary bridge rectifier or varistor'
    ],
    'Horizontal / Vertical Lines on Panel': [
        'COF (Chip-On-Film) tab bonding flex cable delaminated from glass substrate',
        'T-Con board gamma reference buffer IC failure',
        'Internal glass panel micro-crack or localized liquid seepage',
        'Driver IC row/column gate driver failure'
    ],
    'Distorted Picture / Color Ghosting': [
        'T-Con board AS15-F / Gamma IC overheating and drifting calibration',
        'LVDS cable loose or interference from unshielded internal wiring',
        'Video processor color decoder processing failure on motherboard',
        'Display panel color filter aging or moisture exposure'
    ],
    'Audio / Speaker Crackling or Mute': [
        'Internal paper cone speakers torn, disintegrated, or voice coil charred',
        'Class-D audio power amplifier IC on main motherboard blown',
        'Audio jack sensing switch stuck in headphone mode',
        'Sound format mismatch in TV digital optical/HDMI ARC audio settings'
    ],
    'HDMI / Port No Signal Input': [
        'HDMI port physical contact pins bent, broken, or pushed back',
        'HDMI ESD protection diodes or switcher IC on motherboard blown by hot-plugging',
        'Source device resolution output unsupported by TV display capability',
        'Cold solder joints on surface-mount HDMI female receptacle'
    ],
    'Smart TV Bootloop / WiFi Drop': [
        'eMMC flash storage memory worn out or OS partition corrupted',
        'Internal USB WiFi/Bluetooth combo module PCB hardware failure',
        'Insufficient system RAM causing smart OS kernel panic on startup',
        'Unfinished over-the-air (OTA) firmware update causing boot bricking'
    ],
    'Cracked Panel / Glass Damage': [
        'Direct physical impact from ball, toy, or accidental drop',
        'Excessive structural twisting force during wall-mount installation',
        'Thermal stress fracture from localized heat source',
        'Internal liquid crystal fluid leaked across fracture lines'
    ],

    'Microwave Runs But Not Heating': [
        'High voltage magnetron vacuum tube filament burned out or vacuum lost',
        'High voltage capacitor shorted or internal bleed resistor failed',
        'High voltage rectifier diode shorted or cracked under reverse breakdown',
        'HV transformer secondary high-voltage winding open-circuit'
    ],
    'Sparking / Arcing Inside Cavity': [
        'Mica waveguide cover sheet charred or saturated with grease/carbon',
        'Cavity interior enamel paint scratched or exposed bare metal arcing',
        'Metal rack or utensils with metallic trim accidentally placed inside',
        'Magnetron antenna dome tip burned or pitted from standing wave feedback'
    ],
    'Turntable Plate Not Rotating': [
        'Synchronous bottom turntable motor 21V/220V coil burned or gear stripped',
        'Plastic turntable drive coupling center piece cracked or rounded off',
        'Under-tray roller ring wheel jammed with food crumbs or detached',
        'Microcontroller turntable motor drive triac open on control board'
    ],
    'Touchpad / Keypad Not Responding': [
        'Membrane ribbon cable oxidized or loose in PCB zero-insertion-force connector',
        'Conductive silver traces within membrane keypad worn or broken',
        'Moisture ingress behind touchpad bezel shorting membrane contacts',
        'Control board microcontroller input pins latched by static shock'
    ],
    'Exhaust Fan / Internal Light Blown': [
        'Special high-temperature halogen cavity light bulb filament burned out',
        'Exhaust cooling fan motor bearings gummed up with solidified oil and vapor',
        'Thermal fuse or thermostatic bimetal cut-out switch open',
        'Light socket socket harness wire disconnected'
    ],
    'Burning Smell or Smoke Emission': [
        'Accumulated food grease on heating elements or ceiling baking carbon',
        'High voltage transformer insulating varnish melting under excessive load',
        'High voltage capacitor leaking dielectric fluid under thermal breakdown',
        'Plastic turntable motor coil winding burning out'
    ],
    'Loud Humming / Buzzer Noise': [
        'High voltage transformer core laminations loose and vibrating at 50Hz',
        'Shorted high-voltage diode putting transformer under severe overload',
        'Magnetron magnetic pole pieces loose or cracked',
        'Cooling fan blade hitting surrounding sheet metal cowl'
    ],
    'Door Latch / Switch Interlock Failure': [
        'Door microswitch contact points burned or welded by high inrush current',
        'Plastic door latch hooks broken or worn down, not depressing switches',
        'Door hinge pin bent, causing door to sit out of alignment',
        'Monitor switch failure blowing the internal line ceramic fuse upon door opening'
    ],

    'Laptop Not Powering On / Dead': [
        'DC-in charging jack center pin broken or cracked solder joints on motherboard',
        'Main motherboard 19V primary power rail MOSFET shorted to ground',
        'Embedded Controller (EC / KBC) chip corrupted or failed 3.3V/5V standby rail',
        'Power adapter charger brick failed or cable internally severed'
    ],
    'Battery Not Charging / Draining Fast': [
        'Lithium-ion battery cells reached end of operational charge cycles',
        'Motherboard battery charging IC (ISL/TI chip) blown or disconnected',
        'Windows battery management driver reporting incorrect ACPI state',
        'Severe parasitic background application battery drain'
    ],
    'Screen Flickering / Dim Display': [
        'eDP / LVDS display flex ribbon cable damaged at the display hinge pinch point',
        'IPS display panel backlight LED driver circuit failing',
        'Display refresh rate misconfiguration or outdated graphics display driver',
        'Cold solder joint on screen panel logic PCB'
    ],
    'Overheating & Sudden Shutdown': [
        'Thermal heatsink exhaust fins heavily clogged with felted carpet and dust lint',
        'Original thermal paste dried up, cracked, and lost thermal conductivity',
        'Centrifugal cooling fan bearing seized, spinning slow, or completely stalled',
        'CPU/GPU thermal throttling tripping hardware emergency shutdown limit'
    ],
    'Keyboard Keys Not Working': [
        'Conductive traces on keyboard membrane interrupted by dust or micro-corrosion',
        'Liquid residue or sticky beverage spilled beneath keycaps',
        'Keyboard flex ribbon cable unseated from motherboard ZIF connector',
        'Mechanical key switch leaf spring bent or contaminated'
    ],
    'Blue Screen of Death / OS Crash': [
        'Faulty RAM memory module producing uncorrectable parity bit errors',
        'NVMe SSD or SATA drive developing unreadable bad storage sectors',
        'Corrupted Windows kernel system files or incompatible third-party driver',
        'CPU unstable undervolt or overheating under heavy load'
    ],
    'Trackpad / Cursor Jumping': [
        'Lithium-ion battery underneath trackpad swelling and applying physical pressure',
        'Trackpad grounding spring finger lost contact with magnesium chassis',
        'Third-party noisy or ungrounded AC power adapter inducing electrical capacitive noise',
        'Trackpad surface greasy or moisture trapped under edges'
    ],
    'Liquid Spill / Sticky Chassis': [
        'Liquid ingress causing electrochemical corrosion on sensitive SMD resistors',
        'Direct short circuit on active 3.3V, 5V, or 19V system power rails',
        'Sticky sugar residues preventing keyboard mechanism and fan motion',
        'Battery protection circuit board compromised by water contact'
    ],

    'Desktop No Display / Beep Codes': [
        'RAM module contact gold fingers oxidized or module unseated from DIMM slot',
        'Dedicated graphics card PCIe slot contact loose or auxiliary PCIe 8-pin disconnected',
        'Motherboard BIOS CMOS battery voltage dropped below 2.8V',
        'Processor socket pin bent or thermal paste bridging socket pins'
    ],
    'Power Supply Unit / SMPS Blown': [
        'Primary high-voltage electrolytic smoothing capacitors burst or leaking',
        'Active PFC switching transistor shorted due to utility power surge',
        'Internal cooling fan died, causing thermal runaway in SMPS coils',
        'Short-circuited 12V rail peripheral drawing overcurrent shutdown'
    ],
    'Frequent Freezing / CPU Overheat': [
        'CPU cooler mounting push-pins or screws loose; no mounting pressure on IHS',
        'Thermal paste completely dried to chalk or plastic peel left on cooler base',
        'Chassis intake and exhaust fans not creating positive pressure airflow',
        'CPU pump on All-In-One (AIO) liquid cooler seized or air-locked'
    ],
    'Hard Drive Clicking / Disk Read Error': [
        'Hard disk mechanical read/write head assembly crashed onto magnetic platter',
        'Drive spindle motor bearing seized or struggling to maintain RPM',
        'SATA data or power cable loose, oxidized, or defective',
        'File system partition table or Master Boot Record corrupted'
    ],
    'RAM / Memory Fault Detection': [
        'Memory stick damaged by electrostatic discharge (ESD) during handling',
        'Motherboard DIMM slot trace damaged or dust accumulation in pins',
        'Incompatible XMP/DOCP memory overclock profile enabled in BIOS',
        'Mixed memory sticks with mismatched timings causing bus instability'
    ],
    'GPU / Graphics Card Artifacts': [
        'VRAM memory chip solder balls cracked from repeated thermal cycling',
        'GPU core silicon degraded or silicone thermal pads dried out',
        'PCIe slot power delivery circuit capacitors degraded',
        'VBIOS corrupted or unstable core clock frequency'
    ],
    'USB / Audio Front Ports Dead': [
        'Front panel I/O internal header cable disconnected from motherboard header',
        'USB port physical tongue broken and ground pins shorted to shield',
        'Southbridge / chipset controller USB channel damaged by faulty flash drive',
        'Realtek audio high-definition codec chip blown on motherboard'
    ],
    'System Boot Failure / No OS Found': [
        'Boot storage drive failed to initialize or disappeared from BIOS drive list',
        'UEFI EFI System Partition bootloader files deleted or scrambled',
        'BIOS boot order changed to network boot or empty optical drive',
        'Storage drive SATA/NVMe controller circuit dead'
    ],

    'Display Cracked / Touch Unresponsive': [
        'Direct impact caused crack through tempered glass and digitizer sensor layer',
        'OLED display substrate fractured, causing bleeding black ink spots',
        'Touch digitizer flex cable disconnected from motherboard after a drop',
        'Touch controller IC damaged or cold solder joints on motherboard'
    ],
    'Battery Swollen / Fast Discharging': [
        'Internal lithium polymer battery pouch gas generation due to cell aging',
        'Battery health degraded below 70% maximum chemical capacity',
        'Sub-board or mainboard component drawing parasitic standby leakage current',
        'Aggressive high-wattage fast charging in high ambient temperature'
    ],
    'Charging Port Loose / Moisture Error': [
        'Type-C or Lightning charging socket packed with pocket lint and debris',
        'Charging port center tongue pins bent or solder connection cracked off PCB',
        'Liquid or corrosion bridging the moisture detection sensor pins',
        'Charging sub-board ribbon flex cable torn or unclipped'
    ],
    'Speaker / Microphone Muffled': [
        'Microphone acoustic port holes clogged with dust, sweat, or makeup',
        'Earpiece speaker mesh packed with earwax and oily skin debris',
        'Speaker voice coil torn or diaphragm dislocated after a drop',
        'Audio IC codec channel distorted or bottom flex connection loose'
    ],
    'Water Damage / Submerged Phone': [
        'Water entered through speaker grills, SIM tray gasket, and charging port',
        'Electrochemical corrosion spreading across surface-mounted capacitors and PMIC',
        'Display backlight layer contaminated with water spots and streaks',
        'Battery BMS board triggered short-circuit protection lockout'
    ],
    'Phone Stuck on Boot Logo': [
        'Operating system system image corrupted during interrupted system update',
        'UFS / eMMC internal storage chip memory wear-out or read-only mode',
        'Power key switch stuck down, causing endless reboot loop',
        'CPU / RAM double-deck solder balls cracked beneath shield can'
    ],
    'Camera Blurry / Focus Shaking': [
        'Optical Image Stabilization (OIS) gyroscope voice coil motor broken',
        'Camera lens protective glass scratched, smudged, or cracked',
        'Camera sensor module flex cable disconnected or sensor shifted',
        'Dust particle trapped inside sealed autofocus lens barrel'
    ],
    'Network / SIM Card Not Detected': [
        'SIM tray ejector mechanism bent or internal reader contact pins snapped',
        'Baseband processor / RF transceiver IC power circuit failure',
        'Internal coaxial RF antenna cable unseated from motherboard connector',
        'SIM card chip scratched or network carrier profile corrupted'
    ],

    'Paper Jam in Roller Feed': [
        'Rubber paper pickup roller coated with paper dust and lost frictional grip',
        'Small scrap of torn paper, staple, or paperclip lodged in feed path',
        'Paper sensor mechanical flag lever stuck or optical sensor dirty',
        'Paper tray guides misadjusted, allowing sheets to feed crookedly'
    ],
    'Faded / Streaky / Blank Page Print': [
        'Inkjet printhead microscopic nozzles dried and clogged with coagulated ink',
        'Laser printer toner cartridge drum low, scratched, or waste hopper full',
        'Laser transfer roller coated with toner dust or high-voltage bias weak',
        'Printhead ribbon cable loose or head cleaning suction pump failing'
    ],
    'Cartridge / Toner Not Recognized': [
        'Smart chip on ink cartridge/toner dirty, oxidized, or defective',
        'Internal printer spring contact pins bent or misaligned',
        'Regional cartridge coding mismatch or non-genuine firmware block',
        'Cartridge not seated fully into the carriage latch cradle'
    ],
    'Printer Offline / WiFi Connection Dropped': [
        'Printer wireless network module disconnected from router DHCP lease',
        'Windows Print Spooler service stopped or stale print job hung in queue',
        'USB data cable longer than 3 meters causing signal packet drops',
        'Router 2.4GHz band channel changed or printer assigned duplicate IP'
    ],
    'Scanner Carriage Stuck / Grinding Sound': [
        'Scanner carriage stepper motor gear teeth stripped or belt slipped',
        'Glass flatbed scanner guide rail dried of lubricant, causing friction',
        'Contact Image Sensor (CIS) optical calibration strip dirty',
        'Scanner transit lock switch inadvertently engaged'
    ],
    'Ink Absorber Pad Full / Error 5B00': [
        'Internal porous felt waste ink pads completely saturated with purge ink',
        'Firmware waste ink counter reached factory-set purge cycle limit',
        'Purge tube disconnected and leaking into printer chassis',
        'Service tool reset required along with physical pad replacement'
    ],
    'Paper Feed Double Grabbing': [
        'Separation pad cork or rubber friction friction surface worn slick',
        'Paper stack has high static electricity or ambient humidity',
        'Paper tray bottom elevator spring weak or missing tension',
        'Using paper stock heavier or lighter than rated printer specifications'
    ],
    'Continuous Roller Whining Noise': [
        'Paper feed drive gear train bushings dried out and grinding',
        'Fuser unit pressure roller bearings worn or Teflon film sleeve torn',
        'Paper exit roller drive belt slipping or rubbing against plastic guide',
        'Main drive motor assembly reaching mechanical lifespan'
    ],

    'RO Water Not Flowing / Tank Empty': [
        'Sediment pre-filter or activated carbon block completely choked with silt',
        'RO booster pump head diaphragm damaged, producing insufficient 80 PSI pressure',
        'Inlet 24V DC solenoid valve coil burned out or stuck closed',
        'Semi-permeable thin-film composite (TFC) RO membrane clogged with scale',
        'Low pressure switch (LPS) not detecting adequate municipal inlet water'
    ],
    'Geyser Not Heating Water': [
        'Tubular immersion heating element copper sheath split or coil burned out',
        'Capillary stem thermostat contacts pitted and remaining permanently open',
        'Thermal safety cut-out switch tripped due to dry heating',
        'Heavy calcium carbonate scale layer insulating element from surrounding water'
    ],
    'Water Leaking From Tank / Piping': [
        'Inner stainless steel storage tank seam corroded or pinhole puncture',
        'Threaded inlet/outlet braided hose connector washer hardened or missing',
        'Multi-function safety valve (MFV) dripping due to thermal expansion pressure',
        'Purifier push-fit quick-connect collet loose or O-ring sliced by tubing'
    ],
    'Continuous Beeping / Filter Expired Light': [
        'Built-in electronic litre counter reached maximum 6,000L filtration cycle',
        'UV lamp ballast controller detected burnt UV tube or low UV intensity',
        'Filter life electronic RFID sensor not reset after cartridge replacement',
        'Purifier controller detecting water leakage in bottom safety tray'
    ],
    'TDS High / Saline Taste in Drinking Water': [
        'RO membrane pores expanded or membrane seal bypass letting raw water pass',
        'TDS adjuster valve opened excessively, mixing untreated water into pure line',
        'Post-carbon polishing cartridge exhausted or releasing fine carbon dust',
        'Raw municipal water input TDS surged beyond purifier membrane rating'
    ],
    'Geyser Thermostat Overheating / Steam Blowing': [
        'Primary thermostat contacts welded shut, preventing temperature shutoff',
        'Secondary thermal cut-out safety device failed to pop at 90°C limit',
        'Multi-function pressure relief valve spring jammed with lime scale',
        'Thermostat sensor bulb dislodged from the copper immersion pocket'
    ],
    'Booster Pump Vibration / High Pressure Leak': [
        'Pump head 3-chamber diaphragm cracked or delivery check valves torn',
        'Pump motor front ball bearing corroded from previous water seepage',
        'Pump mounting rubber feet detached from chassis frame',
        'High pressure switch (HPS) failed to shut off pump when tank filled'
    ],
    'Electric Shock / Earthing Leakage on Tap': [
        'Heating element metal sheath ruptured, exposing live 230V coil to water',
        'Electrical earthing wire disconnected at plug, wall socket, or geyser tank',
        'Sacrificial magnesium anode rod completely dissolved, accelerating tank galvanic corrosion',
        'Internal wiring insulation melted against hot water storage tank'
    ]
}

# -------------------------------------------------------------
# 2. Suggested Safe DIY Solutions (English Default)
# -------------------------------------------------------------
SUGGESTED_SOLUTIONS_MAP = {
    'Water Inlet Problem': [
        'Verify that the water tap connected to the machine is fully turned open.',
        'Unscrew the cold water inlet hose and check if the small plastic mesh filter has sand or scale. Rinse it under a tap.',
        'Inspect the inlet hose along its length to ensure it is not pinched or kinked behind the machine.',
        'Ensure that household water pressure is normal by testing nearby kitchen/bathroom taps.'
    ],
    'Drainage Blockage': [
        'Locate the small access door at the bottom right corner of the washing machine.',
        'Place a shallow tray or towel on the floor, unscrew the round drain filter cap, and remove any coins, hairpins, or lint.',
        'Check the drain hose pipe outlet to make sure it is not submerged in deep water or kinked.',
        'Run a short Rinse + Spin cycle to verify if water drains smoothly.'
    ],
    'Spin & Vibration Noise': [
        'Pause the cycle, open the door, and manually redistribute heavy towels or blankets evenly around the drum.',
        'Place your hands on opposite corners of the machine and rock it gently. If it wobbles, adjust the screw-type leveling feet.',
        'Ensure the machine is not installed on an uneven wooden platform or slippery wet tile.'
    ],
    'Drum Not Rotating': [
        'Turn off the power switch, unplug the machine, and try rotating the drum gently by hand to feel for physical jams.',
        'Listen carefully when starting a cycle: if the motor hums but the drum stays still, do not force it (belt issue).',
        'Avoid overloading the drum with dry clothes exceeding the machine weight capacity.'
    ],
    'Power / Machine Not Turning On': [
        'Plug a known working device (like a table lamp or phone charger) into the wall socket to confirm electricity is working.',
        'Check if your home MCB / circuit breaker has tripped in the main distribution box.',
        'Ensure the door or lid is closed firmly until a distinct click is heard.',
        'Unplug the power cord for 5 minutes, plug it back in firmly, and press the Power button.'
    ],
    'Door Lock / Latch Error': [
        'Gently push firmly against the door handle while pressing Start to ensure the latch switch makes full contact.',
        'If the door is stuck after a wash cycle, wait 3 minutes for the thermal lock to automatically cool and release.',
        'Inspect the plastic latch hook for visible cracks or foreign debris.'
    ],
    'Water Leaking From Bottom': [
        'Pull out the detergent dispenser drawer completely and rinse out any hardened soap residue blocking the water jets.',
        'Inspect the front door rubber gasket for trapped coins, pins, or small tears.',
        'Verify that the bottom drain filter cap was screwed back on tightly.'
    ],
    'Program / PCB Error Code': [
        'Note down the exact error letters shown on the display (e.g., dE, 4E, OE, UE, LE).',
        'Power off the machine and unplug the wall cord for 10 minutes to reset the internal microcomputer memory.',
        'Check if the water supply is open and the drain hose is clear as indicated by common code tables.'
    ],

    'No Cooling / Warm Cabin': [
        'Check that the internal temperature dial or digital display is set to Medium / Normal (3°C to 4°C for fridge, -18°C for freezer).',
        'Ensure there is at least 3 to 4 inches of clear space around the back and sides of the refrigerator for heat ventilation.',
        'Avoid overcrowding food shelves or blocking the cold airflow vents on the back interior wall.',
        'Listen for the soft hum of the compressor at the rear bottom. If silent or clicking every few minutes, professional inspection is required.'
    ],
    'Compressor Continuous Running': [
        'Check if the door has been opened frequently or left ajar.',
        'Inspect the rubber door gasket: close the door on a currency note or piece of paper. If it slips out freely, the seal is leaking warm air.',
        'Clean dust and pet hair from the condenser coils located at the back or underneath using a soft dry brush.'
    ],
    'Excessive Frost & Ice Buildup': [
        'For direct-cool single door models, press the center red defrost button on the thermostat dial.',
        'Ensure the freezer door seals airtight with no gaps around the corners.',
        'Do not place hot or steaming food vessels directly into the refrigerator without cooling first.'
    ],
    'Water Leaking Inside Fridge': [
        'Locate the small defrost drain funnel at the bottom of the inside back wall (behind vegetable crisper drawer).',
        'Pour half a cup of warm water mixed with mild baking soda into the drain hole to clear any soft slime or blockage.',
        'Ensure food items are not touching the cold rear interior wall where condensation naturally trickles down.'
    ],
    'Strange Humming / Clicking Noise': [
        'Check if the refrigerator is slightly tilted backward as recommended by manufacturers to let doors self-close.',
        'Ensure glass bottles or plastic containers on door shelves are not vibrating against each other.',
        'Move the unit slightly away from adjacent walls to verify external pipes are not rattling against the wall.'
    ],
    'Fridge Freezing Everything': [
        'Increase the temperature setting to a warmer level (e.g., from 1 to 3, or set digital fridge to 5°C).',
        'Keep sensitive green leafy vegetables inside the sealed crisper drawer rather than open top shelves.'
    ],
    'Power Failure / Dead Refrigerator': [
        'Verify that the refrigerator plug is firmly inserted into a 16A grounded power socket.',
        'Test the wall socket using an electric iron or mixer to verify mains power delivery.',
        'Check if the external voltage stabilizer (if used) shows Green light or error cut-off.'
    ],
    'Door Gasket / Seal Issue': [
        'Wipe the rubber door seal clean with warm soapy water to remove sticky spills.',
        'If the seal is slightly warped, warm it gently with a hairdryer on low heat while pressing it against the metal frame to restore magnetic contact.'
    ],

    'AC Not Cooling / Warm Air': [
        'Open the indoor front cover, pull out both mesh air filters, rinse under running tap water, dry completely, and reinstall.',
        'Check your remote control screen: ensure the mode is explicitly set to COOL (Snowflake icon), NOT Fan or Dry mode.',
        'Set temperature to 24°C and ensure doors and windows in the room are closed firmly.',
        'Check if the outdoor unit fan is spinning freely and no cloth or carton is blocking its airflow.'
    ],
    'Water Dripping / Indoor Leaking': [
        'Inspect the outdoor end of the transparent drain pipe to verify water is dripping out freely.',
        'If the outdoor pipe is blocked by dirt, gently tap it or blow air through to dislodge the dust plug.',
        'Ensure the indoor unit is mounted horizontally and not tilted towards the wrong side.'
    ],
    'Foul Odor / Stinky Airflow': [
        'Wash the mesh air filters with warm water and a mild anti-bacterial liquid dish soap.',
        'Run the AC in FAN mode at high speed for 30 minutes with windows open to dry out internal moisture on the coils.',
        'Avoid keeping shoe racks or damp mop buckets directly below the indoor unit.'
    ],
    'Outdoor Fan / Compressor Not Starting': [
        'Turn off the AC via remote, switch off the dedicated AC wall MCB switch, wait 5 minutes, and switch back on.',
        'Check if the outdoor stabilizer (if present) indicates a low voltage cut-off (less than 180V).'
    ],
    'Remote Control / Sensor Not Responding': [
        'Replace both AAA batteries inside the remote control with fresh alkaline batteries.',
        'Clean the clear plastic lens at the top of the remote and the display window on the indoor AC panel.',
        'Test the remote by opening your smartphone camera, pointing the remote at the camera lens, and pressing buttons to see if the IR emitter flashes purple.'
    ],
    'High Power Tripping / MCB Trip': [
        'Do not repeatedly reset the MCB if it trips immediately with a loud snap or spark (danger of electrical short circuit).',
        'Ensure no other high-load appliances (geyser, microwave, iron) are operating on the same circuit branch.',
        'Keep the AC switched off and book a technician immediately.'
    ],
    'Loud Rattling / Vibration Noise': [
        'Ensure the indoor unit front filter cover is snapped securely into place on both left and right latches.',
        'Check if the outdoor unit is mounted on solid wall brackets with rubber vibration isolator pads intact.'
    ],
    'Ice Formation on Evaporator Coils': [
        'Switch the unit off immediately and turn on FAN ONLY mode to melt the accumulated frost without damaging the compressor.',
        'Wash the air filters thoroughly to restore airflow.',
        'If ice returns within 30 minutes after cleaning filters, keep AC off (refrigerant leak).'
    ],

    'Black Screen With Audio Working': [
        'Shine your smartphone flashlight closely at the dark TV screen while a show is playing. If faint ghost silhouettes are visible, the display panel works and backlights require service.',
        'Unplug the TV from the wall, press and hold the physical power button on the TV frame for 30 seconds to discharge residual power, and plug back in.',
        'Verify that the screen brightness and backlight settings were not set to zero in the Picture Menu.'
    ],
    'No Power / Standby Red Light Only': [
        'Press the physical Power button on the bottom bezel or rear of the TV rather than relying only on the remote.',
        'Unplug the power cord for 15 minutes to allow the power supply protection circuit to reset.',
        'Check the wall socket by plugging in a mobile phone charger.'
    ],
    'Horizontal / Vertical Lines on Panel': [
        'Disconnect all external HDMI cables and set-top boxes to check if the lines appear on the TV home menu.',
        'Gently check if the TV frame is under mechanical torsion or pressure from wall mounts.'
    ],
    'Distorted Picture / Color Ghosting': [
        'Unplug and firmly reinsert the HDMI cable at both the TV end and set-top box / streaming stick end.',
        'Try connecting the HDMI cable to a different HDMI port (e.g., HDMI 2 instead of HDMI 1).',
        'Open the TV Settings > Picture > Reset Picture Settings to default.'
    ],
    'Audio / Speaker Crackling or Mute': [
        'Check if the Mute button was accidentally pressed or volume is turned down.',
        'Open Sound Settings and toggle between TV Speakers and External Audio.',
        'Disconnect any Bluetooth headphones or optical cables paired with the TV.'
    ],
    'HDMI / Port No Signal Input': [
        'Ensure the external set-top box, gaming console, or laptop is switched on with power indicator glowing.',
        'Use the TV remote Input / Source button to select the matching HDMI port number.',
        'Try using a different high-speed HDMI cable to rule out wire breakage.'
    ],
    'Smart TV Bootloop / WiFi Drop': [
        'Unplug the TV power cord, wait 60 seconds, and reconnect while holding the physical Power button.',
        'Restart your home WiFi router by turning it off for 30 seconds.',
        'Forget the WiFi network on your TV and re-enter the WiFi password carefully.'
    ],
    'Cracked Panel / Glass Damage': [
        'Do not touch or apply pressure to cracked glass areas.',
        'Unplug the TV from power to prevent electrical arcing across damaged panel circuitry.'
    ],

    'Microwave Runs But Not Heating': [
        'Place a microwave-safe mug with 1 cup of tap water inside and run on HIGH for 60 seconds.',
        'Verify that the appliance is not operating in DEMO mode (consult your user manual to disable demo mode).',
        'Never operate the microwave when completely empty.'
    ],
    'Sparking / Arcing Inside Cavity': [
        'Turn off the microwave immediately and unplug it.',
        'Check that no aluminum foil, gold-rimmed bowls, or metal spoons were placed inside.',
        'Inspect the small brown/silver mica plate on the right interior wall. If it has burned black spots or grease, it must be replaced.'
    ],
    'Turntable Plate Not Rotating': [
        'Remove the glass turntable plate and circular roller guide ring.',
        'Clean any food crumbs or spills from the bottom cavity track.',
        'Ensure the plastic hub at the center aligns properly with the underside notches of the glass plate.'
    ],
    'Touchpad / Keypad Not Responding': [
        'Wipe the touchpad surface with a soft, slightly damp cloth and dry thoroughly.',
        'Check if the CHILD LOCK function is active (usually indicated by a Padlock icon or L on display). Hold the STOP/CLEAR button for 3 seconds to unlock.',
        'Unplug the unit for 5 minutes to reset the microcomputer.'
    ],
    'Exhaust Fan / Internal Light Blown': [
        'Ensure the door is fully shut and the latch engages.',
        'The microwave will still heat food safely if only the internal bulb is blown, but professional bulb replacement is recommended.'
    ],
    'Burning Smell or Smoke Emission': [
        'Immediately switch off the wall socket and unplug the appliance.',
        'Check if burnt popcorn or food crumbs are smoking on the cavity ceiling or floor.',
        'If the smell is electrical/plastic and cavity is clean, keep unplugged (HV transformer).'
    ],
    'Loud Humming / Buzzer Noise': [
        'Ensure the microwave is placed on a flat, sturdy kitchen counter with rubber feet resting evenly.',
        'Check that the glass plate is centered properly on the roller ring.'
    ],
    'Door Latch / Switch Interlock Failure': [
        'Inspect the plastic door hooks for physical breakage.',
        'Close the door firmly to ensure both top and bottom interlock switches engage.'
    ],

    'Laptop Not Powering On / Dead': [
        'Disconnect all external USB drives, mouse dongles, and HDMI cables.',
        'Verify that the charger brick LED light is glowing. Check if the charging port on the laptop shows an amber or white light.',
        'Perform a hard power reset: unplug the charger, press and hold the Power button for 30 continuous seconds, then reconnect only the charger and try powering on.',
        'Try an alternative compatible laptop charger to rule out an adapter fault.'
    ],
    'Battery Not Charging / Draining Fast': [
        'Inspect the charging pin and laptop port for accumulated lint or debris; clean gently with a soft dry toothbrush.',
        'In Windows, right-click the Start button, open Device Manager > Batteries, right-click Microsoft ACPI-Compliant Control Method Battery, and select Uninstall device, then restart your laptop.',
        'Lower screen brightness to 60% and close heavy background applications.'
    ],
    'Screen Flickering / Dim Display': [
        'Slowly tilt the laptop display screen back and forth between 45 and 120 degrees. If the flicker changes with movement, the internal display ribbon cable is damaged.',
        'Press Windows key + Ctrl + Shift + B simultaneously to restart the graphics driver.',
        'Boot into BIOS setup (usually pressing F2, F10, or Del on startup). If it still flickers in BIOS, the fault is hardware.'
    ],
    'Overheating & Sudden Shutdown': [
        'Always place the laptop on a hard, flat desk rather than beds, blankets, or laps that block bottom air intake vents.',
        'Use a can of compressed air or gentle blow to clear dust from side and rear exhaust vents.',
        'Check Windows Task Manager (Ctrl + Shift + Esc) to see if rogue processes are running CPU at 100% continuously.'
    ],
    'Keyboard Keys Not Working': [
        'Gently turn the laptop upside down and tap the base lightly to dislodge dust particles beneath the keycaps.',
        'Plug in an external USB keyboard. If the USB keyboard works normally, the laptop physical keyboard hardware requires repair.',
        'Check if the Filter Keys setting was accidentally turned on in Windows Accessibility Settings.'
    ],
    'Blue Screen of Death / OS Crash': [
        'Note down the Stop Code displayed on the blue screen (e.g., MEMORY_MANAGEMENT, CRITICAL_PROCESS_DIED).',
        'Restart your laptop in Safe Mode to check if a recent software update caused the crash.',
        'Unplug any recently attached external hardware devices.'
    ],
    'Trackpad / Cursor Jumping': [
        'Disconnect the AC charger. If cursor jumping stops immediately when running on battery, your charger is causing electrical ground noise.',
        'Clean the trackpad surface with a microfiber cloth slightly moistened with isopropyl alcohol.',
        'Inspect the laptop keyboard deck: if the trackpad is raised or bulging, the battery underneath is swollen and must be replaced immediately.'
    ],
    'Liquid Spill / Sticky Chassis': [
        'Immediately turn off the laptop, unplug the charger, and do NOT attempt to turn it on.',
        'Invert the laptop into an open V-tent shape on a dry towel to let liquid drain away from the motherboard.',
        'Do NOT use a hot hair dryer or place in uncooked rice. Book a technician for ultrasonic cleaning.'
    ],

    'Desktop No Display / Beep Codes': [
        'Check that the monitor display cable (HDMI / DisplayPort) is plugged into the dedicated graphics card port, NOT the motherboard port.',
        'Turn off power, unplug cord, open the side panel, and unclip and firmly reseat the RAM memory sticks until both clips click.',
        'Ensure the monitor power cable is secure and the monitor input is set to the correct HDMI / DP channel.'
    ],
    'Power Supply Unit / SMPS Blown': [
        'Check if the master rocker switch (I/O) at the back of the desktop power supply is switched to I (ON).',
        'Verify the main power cord is seated firmly in the three-prong PSU receptacle.',
        'Do not attempt to open a desktop power supply unit (contains dangerous high-voltage capacitors).'
    ],
    'Frequent Freezing / CPU Overheat': [
        'Check that all desktop chassis fans and the CPU cooler fan are spinning when powered on.',
        'Remove accumulated dust filters on the front, top, and bottom of the desktop cabinet.',
        'Ensure the desktop cabinet is not enclosed inside a cramped wooden desk cavity.'
    ],
    'Hard Drive Clicking / Disk Read Error': [
        'If an internal hard disk makes repetitive clicking or scratching sounds, power down immediately to prevent permanent data platter damage.',
        'Check that SATA data and power cables are connected securely to the storage drive.',
        'If using an SSD, verify that it appears in the BIOS system hardware list.'
    ],
    'RAM / Memory Fault Detection': [
        'If using two RAM sticks, try booting with only one stick installed in Slot 2 to identify a faulty module.',
        'Clean the gold contacts of the RAM stick with a clean soft pencil eraser and wipe dry.'
    ],
    'GPU / Graphics Card Artifacts': [
        'Check if the auxiliary 6-pin / 8-pin PCIe power cables are firmly plugged into the graphics card.',
        'Reinstall clean graphics card drivers using manufacturer software (NVIDIA GeForce Experience or AMD Adrenalin).'
    ],
    'USB / Audio Front Ports Dead': [
        'Test the USB device in the rear motherboard ports directly on the back of the computer tower.',
        'Open the case and verify the front panel USB and HD Audio header cables are seated into the motherboard pins.'
    ],
    'System Boot Failure / No OS Found': [
        'Remove all inserted USB flash drives, memory cards, and external hard drives and reboot.',
        'Enter BIOS (F2 or Del key) and ensure your primary SSD is listed as Boot Option #1.'
    ],

    'Display Cracked / Touch Unresponsive': [
        'Perform a forced restart: press and hold Power + Volume Down buttons simultaneously for 12 seconds.',
        'Remove any thick screen protector or case that might be causing touch sensitivity interference.',
        'If touch is partially working, back up your critical phone photos and data to cloud storage immediately.'
    ],
    'Battery Swollen / Fast Discharging': [
        'Inspect the phone back cover: if the back panel is lifting, bulging, or separating, stop using the phone and do NOT charge it.',
        'Check Settings > Battery to see which apps are consuming unusual power in the background.',
        'Use only the original manufacturer charging adapter and certified cable.'
    ],
    'Charging Port Loose / Moisture Error': [
        'Use a wooden toothpick or dry antistatic brush to gently clean pocket lint from inside the charging port.',
        'If a "Moisture Detected" warning appears, do not charge; leave the phone upright in a well-ventilated room for 2 hours.',
        'Try a different known working charging cable and wall plug.'
    ],
    'Speaker / Microphone Muffled': [
        'Use a soft-bristled toothbrush to gently clean the bottom speaker holes and top earpiece mesh.',
        'Ensure Bluetooth is turned off so audio is not routing to disconnected wireless earbuds.',
        'Test audio in a voice recorder app to verify microphone input.'
    ],
    'Water Damage / Submerged Phone': [
        'Power off the phone immediately. Do NOT connect a charger under any circumstances.',
        'Remove the SIM tray and shake the phone gently downwards to expel excess water from speaker ports.',
        'Wipe the exterior thoroughly with a dry towel and take to a repair specialist for board de-oxidation.'
    ],
    'Phone Stuck on Boot Logo': [
        'Force restart the phone by holding Power + Volume Down for 10-15 seconds.',
        'Boot into Recovery Mode (Power + Volume Up while connected to PC) and select "Clear Cache Partition".'
    ],
    'Camera Blurry / Focus Shaking': [
        'Wipe the rear camera glass clean with a microfiber cloth.',
        'Gently tap the side of the phone against your palm to see if an OIS sensor magnet is physically stuck.',
        'Remove any third-party camera protective rings or thick magnetic phone cases.'
    ],
    'Network / SIM Card Not Detected': [
        'Toggle Airplane Mode ON, wait 10 seconds, and turn Airplane Mode OFF.',
        'Eject the SIM tray, inspect the SIM card for scratches, wipe the golden contacts with a dry cloth, and reseat firmly.',
        'Test the SIM card in another phone to determine if the issue is with the card or the device.'
    ],

    'Paper Jam in Roller Feed': [
        'Power off the printer and open the main cartridge access door and rear jam clearance door.',
        'Gently pull the jammed paper using BOTH hands in the direction of the paper path to avoid tearing paper scraps inside.',
        'Ensure the paper tray is not filled beyond the maximum fill line indicator.',
        'Fan the stack of paper sheets before loading into the tray to break static cling.'
    ],
    'Faded / Streaky / Blank Page Print': [
        'For inkjet printers, open the printer utility software on your computer and run "Printhead Cleaning" 2 times.',
        'For laser printers, remove the toner cartridge, hold it horizontally, and gently rock it side-to-side 5 times to redistribute toner powder.',
        'Print a nozzle check pattern to identify which color nozzle is blocked.'
    ],
    'Cartridge / Toner Not Recognized': [
        'Remove the cartridge and check that the bright protective plastic tape has been completely peeled off.',
        'Gently wipe the gold microchip contacts on the cartridge with a lint-free dry cloth.',
        'Reinsert the cartridge until it clicks securely into place.'
    ],
    'Printer Offline / WiFi Connection Dropped': [
        'Turn off the printer and Wi-Fi router, wait 30 seconds, and turn them both back on.',
        'On Windows, open Settings > Printers & Scanners, click your printer, open Print Queue, click Printer tab, and uncheck "Use Printer Offline".',
        'Verify that the printer and your computer are connected to the exact same Wi-Fi network (2.4GHz).'
    ],
    'Scanner Carriage Stuck / Grinding Sound': [
        'Check that the physical scanner transit lock switch (usually under the scanner lid or on the bottom) is unlocked.',
        'Turn the printer off, gently slide the scanner lid open, and check for any foreign objects blocking the glass rail.'
    ],
    'Ink Absorber Pad Full / Error 5B00': [
        'Turn off the printer.',
        'The waste ink absorber pads have reached safety limits to prevent internal ink overflow onto desks; pad replacement and electronic counter reset are required.'
    ],
    'Paper Feed Double Grabbing': [
        'Remove the paper stack and ensure paper is completely dry and not curled from humidity.',
        'Adjust the paper width and length guide sliders so they touch the edges of the paper without bending it.'
    ],
    'Continuous Roller Whining Noise': [
        'Check the paper feed tray for foreign objects like paper clips or small pieces of tape.',
        'Clean the rubber feed rollers with a lint-free cloth lightly dampened with distilled water.'
    ],

    'RO Water Not Flowing / Tank Empty': [
        'Verify that the municipal input raw water tap connected to the purifier inlet pipe is turned on.',
        'Check that the purifier power adapter is plugged in and the power switch is glowing.',
        'Ensure the external storage tank valve at the top of the tank is in the open position (parallel to the blue pipe).'
    ],
    'Geyser Not Heating Water': [
        'Check if the geyser wall switch indicator light is turned ON.',
        'Verify that the bathroom MCB switch has not tripped in the electrical panel.',
        'Check if the geyser has an external manual reset button at the bottom; press it firmly with a blunt pin if thermal cut-off tripped.',
        'Do not operate the geyser switch if there is no water flow from the hot water tap (dry burning risk).'
    ],
    'Water Leaking From Tank / Piping': [
        'Identify whether the leak is from a push-fit pipe joint or the metallic braided hose connector.',
        'For push-fit RO fittings, firmly push the white tube into the connector while pulling the small collar ring outward.',
        'Turn off the inlet water valve immediately to prevent floor water damage.'
    ],
    'Continuous Beeping / Filter Expired Light': [
        'The purifier has completed its factory safety filtration volume and requires cartridge replacement to maintain safe drinking water quality.',
        'Check if the raw water supply has run dry, triggering the dry-run protection alarm.'
    ],
    'TDS High / Saline Taste in Drinking Water': [
        'Discard the first 2 full storage tanks of water if you recently replaced filters or membranes.',
        'Test input tap water TDS vs purified water TDS using a digital TDS meter (purified should be 80-90% lower).',
        'Avoid drinking water if it tastes distinctly salty, bitter, or smells unusual.'
    ],
    'Geyser Thermostat Overheating / Steam Blowing': [
        'Immediately turn off the geyser power switch at the wall.',
        'Turn on all hot water bathroom taps fully to release accumulated steam and boiling water safely.',
        'Keep the geyser turned off until a technician inspects the faulty thermostat and pressure relief valve.'
    ],
    'Booster Pump Vibration / High Pressure Leak': [
        'Check if the raw water supply tap is partially restricted, causing pump cavitation and vibration.',
        'Ensure the purifier unit is mounted solidly on the wall brackets.'
    ],
    'Electric Shock / Earthing Leakage on Tap': [
        'DO NOT touch running water or metallic taps while the geyser switch is on.',
        'Switch off the geyser main switch and MCB immediately.',
        'Do not use the geyser until an authorized technician inspects the immersion heating element and home electrical earthing.'
    ]
}
