/**
 * FixConnect - Interactive Appliance Diagnostic Rules & Symptom Inference Engine
 * ==============================================================================
 * Comprehensive client-side decision trees, guided symptom triage questionnaires,
 * and automated technician root-cause probability inference.
 *
 * Covers all appliance categories:
 * - Split & Inverter Air Conditioners
 * - Front-Load & Top-Load Washing Machines
 * - Frost-Free & Direct-Cool Refrigerators
 * - Convection & Solo Microwaves
 * - Home Inverters & Pure Sine Wave UPS
 *
 * 100% self-contained pure JavaScript ES6 module. Zero external dependencies.
 */

class DiagnosticRulesEngine {
  constructor() {
    this.decisionTrees = this.initDecisionTrees();
    this.activeSession = null;
  }

  initDecisionTrees() {
    return {
      // =======================================================================
      // AIR CONDITIONER DECISION TREES
      // =======================================================================
      'AC_NOT_COOLING': {
        category: 'AIR_CONDITIONER',
        title: 'AC Runs But Does Not Cool Room',
        startQuestionId: 'q_ac_airflow',
        questions: {
          'q_ac_airflow': {
            text: 'Is there strong cold air blowing from the indoor unit louvers?',
            options: [
              { label: 'Yes, strong cold airflow is present', nextQuestionId: 'q_ac_room_size' },
              { label: 'Air is blowing, but it feels like normal room temperature (warm fan)', nextQuestionId: 'q_ac_outdoor_compressor' },
              { label: 'Airflow is very weak or barely coming out', nextQuestionId: 'q_ac_filter_blower' }
            ]
          },
          'q_ac_room_size': {
            text: 'Is the room properly sealed (doors/windows closed) and sized appropriately for AC tonnage?',
            options: [
              {
                label: 'Yes, room is sealed and size is correct',
                conclusion: {
                  diagnosis: 'THERMOSTAT_CALIBRATION_OR_HEAT_LOAD',
                  confidence: 0.85,
                  explanation: 'AC is producing cooling, but ambient heat load or thermostat thermistor calibration is preventing room temperature drop.',
                  actionSteps: [
                    'Measure indoor suction air thermistor resistance (nominal 10k at 25C)',
                    'Verify remote temperature setting is at least 4C below current ambient',
                    'Check for direct sun exposure on thin uninsulated roof slab'
                  ],
                  parts: ['PRT-NTC-10K']
                }
              },
              {
                label: 'Windows are open or excessive heat sources (kitchen / direct sun)',
                conclusion: {
                  diagnosis: 'EXCESSIVE_ROOM_HEAT_LOAD',
                  confidence: 0.95,
                  explanation: 'Thermal heat gain into the space exceeds unit cooling capacity.',
                  actionSteps: ['Seal door gaps and install thermal window curtains', 'Re-evaluate required tonnage for space']
                }
              }
            ]
          },
          'q_ac_outdoor_compressor': {
            text: 'Is the outdoor unit fan running and is the compressor humming/vibrating?',
            options: [
              { label: 'Outdoor fan runs, but compressor does NOT turn on or trips after 3 seconds', nextQuestionId: 'q_ac_cap_or_ipm' },
              { label: 'Both outdoor fan and compressor are completely dead (no sound)', nextQuestionId: 'q_ac_outdoor_power' },
              { label: 'Compressor is running continuously, but copper suction pipe is warm/room temp', nextQuestionId: 'q_ac_refrigerant_leak' }
            ]
          },
          'q_ac_cap_or_ipm': {
            text: 'Is the unit a conventional fixed-speed AC or an Inverter AC?',
            options: [
              {
                label: 'Fixed-Speed (Non-Inverter) AC',
                conclusion: {
                  diagnosis: 'COMPRESSOR_RUN_CAPACITOR_FAILURE',
                  confidence: 0.92,
                  explanation: 'The dual run capacitor has lost microfarad capacitance, preventing the auxiliary compressor winding from developing starting torque.',
                  actionSteps: [
                    'Discharge and test capacitor capacitance with DMM (nominal 45uF +/- 5%)',
                    'Check compressor terminal resistance (Common, Start, Run)',
                    'Replace capacitor with heavy-duty 440V burst-proof unit'
                  ],
                  parts: ['PRT-CAP-45UF']
                }
              },
              {
                label: 'Inverter AC (Variable Speed)',
                conclusion: {
                  diagnosis: 'OUTDOOR_INVERTER_IPM_OR_REACTOR_FAILURE',
                  confidence: 0.89,
                  explanation: 'Outdoor inverter board is failing to synthesize 3-phase variable frequency drive power, or IPM overcurrent protection tripped.',
                  actionSteps: [
                    'Test DC bus voltage across capacitor bank (must be 310V to 330V DC)',
                    'Measure stator resistance of BLDC compressor (U-V, V-W, W-U must be equal within 0.05 Ohm)',
                    'Inspect IPM module on outdoor PCB for scorched gate resistors'
                  ],
                  parts: ['PRT-IPM-FSBB30CH60', 'PRT-PCB-OUTDOOR-INV-SNG']
                }
              }
            ]
          },
          'q_ac_outdoor_power': {
            text: 'Is 230V AC mains power reaching the outdoor terminal block terminals 1 and 2?',
            options: [
              {
                label: 'Yes, 230V AC is present at outdoor unit',
                conclusion: {
                  diagnosis: 'OUTDOOR_PCB_SMPS_POWER_SUPPLY_DEAD',
                  confidence: 0.90,
                  explanation: 'Outdoor control board fuse is blown or auxiliary switching power supply (VIPer/TopSwitch) IC has exploded.',
                  actionSteps: ['Check 3.15A ceramic fuse on outdoor PCB', 'Inspect varistor (MOV) for surge puncture'],
                  parts: ['PRT-FUSE-20A-CERAMIC', 'PRT-PCB-OUTDOOR-INV-LG']
                }
              },
              {
                label: 'No, 0V measured at outdoor terminal',
                conclusion: {
                  diagnosis: 'INDOOR_PCB_COMPRESSOR_RELAY_OPEN',
                  confidence: 0.94,
                  explanation: 'Indoor control board is not energizing the outdoor feed relay, or interconnecting wiring is severed.',
                  actionSteps: ['Check indoor board relay coil voltage (12V DC)', 'Inspect interconnecting 3-core cable for rodent chew']
                }
              }
            ]
          },
          'q_ac_refrigerant_leak': {
            text: 'Are there any oily residue spots on the outdoor copper service valve flare nuts?',
            options: [
              {
                label: 'Yes, visible oil film on flare joints',
                conclusion: {
                  diagnosis: 'REFRIGERANT_FLARE_NUT_LEAK',
                  confidence: 0.96,
                  explanation: 'Lubricating POE oil mist has leaked out along with refrigerant charge due to improper flare torque or cracked flare collar.',
                  actionSteps: [
                    'Recover remaining residual gas and cut back deformed copper pipe',
                    'Re-flare pipe using eccentric 45-degree flaring tool and deburring tool',
                    'Torque flare nut with torque wrench to manufacturer Nm spec (typically 35-42 Nm for 3/8")',
                    'Pressure test with dry nitrogen at 350 PSIG for 30 minutes, vacuum to 500 microns, recharge by weight'
                  ],
                  parts: ['PRT-REF-R32-CYL']
                }
              },
              {
                label: 'No oil spots, joints look dry',
                conclusion: {
                  diagnosis: 'EVAPORATOR_U_BEND_LEAK_OR_EEV_CLOG',
                  confidence: 0.88,
                  explanation: 'Internal coil pinhole corrosion (Formicary corrosion) or restricted Electronic Expansion Valve.',
                  actionSteps: ['Perform electronic halogen sniffer probe test across indoor cooling coil', 'Check temperature drop across EEV stepper']
                }
              }
            ]
          },
          'q_ac_filter_blower': {
            text: 'Are the plastic dust mesh filters or the aluminum indoor cooling fins caked with dust?',
            options: [
              {
                label: 'Yes, heavy carpet of dust and lint on filters',
                conclusion: {
                  diagnosis: 'BLOCKED_AIRFLOW_DIRTY_FILTERS',
                  confidence: 0.98,
                  explanation: 'Severe airflow restriction prevents heat transfer into refrigerant, causing coil frosting and low capacity.',
                  actionSteps: ['Wash dust mesh filters under running tap water', 'Clean indoor coil with soft nylon fin comb']
                }
              },
              {
                label: 'Filters are clean, but blower wheel does not spin or spins very sluggishly',
                conclusion: {
                  diagnosis: 'INDOOR_FAN_BLOWER_MOTOR_OR_CAPACITOR_FAIL',
                  confidence: 0.91,
                  explanation: 'Indoor blower motor run capacitor (1.5uF to 2.5uF) open, or cross-flow fan bushings seized with dry grease.',
                  actionSteps: ['Test 1.5uF fan capacitor', 'Lubricate bronze sleeve bearing with synthetic high-temp oil']
                }
              }
            ]
          }
        }
      },

      // =======================================================================
      // WASHING MACHINE DECISION TREES
      // =======================================================================
      'WM_NOT_SPINNING': {
        category: 'WASHING_MACHINE',
        title: 'Washing Machine Washes But Refuses to Spin / Drain',
        startQuestionId: 'q_wm_water_drained',
        questions: {
          'q_wm_water_drained': {
            text: 'Is the tub still full of soapy water when it reaches the spin cycle?',
            options: [
              { label: 'Yes, tub is full of water; water does not drain out', nextQuestionId: 'q_wm_drain_pump' },
              { label: 'No, water drained out completely, but drum stays stationary or makes grinding noise', nextQuestionId: 'q_wm_drum_rotation' }
            ]
          },
          'q_wm_drain_pump': {
            text: 'Do you hear a humming/buzzing sound from the bottom front drain pump area?',
            options: [
              {
                label: 'Yes, pump is buzzing loudly but water not exiting',
                conclusion: {
                  diagnosis: 'DRAIN_PUMP_IMPELLER_JAMMED',
                  confidence: 0.95,
                  explanation: 'A coin, hairpin, safety pin, or toothpick has bypassed the lint trap and physically jammed the pump propeller.',
                  actionSteps: [
                    'Unscrew front lower service filter cap and drain water into shallow tray',
                    'Extract debris with needle-nose pliers',
                    'Verify impeller spins freely with thumb with magnetic detent feel'
                  ]
                }
              },
              {
                label: 'No sound at all from pump',
                conclusion: {
                  diagnosis: 'DRAIN_PUMP_MOTOR_OPEN_OR_TRIAC_BLOWN',
                  confidence: 0.90,
                  explanation: 'Pump motor winding is open circuit or control board drain triac has failed.',
                  actionSteps: ['Measure drain pump terminal resistance (nominal ~165 ohms)', 'Check 230V AC arrival at pump terminals'],
                  parts: ['PRT-PUMP-DRAIN-30W']
                }
              }
            ]
          },
          'q_wm_drum_rotation': {
            text: 'Is the washing machine a Front-Load or Top-Load model?',
            options: [
              { label: 'Front-Load Washing Machine', nextQuestionId: 'q_wm_front_load_spin' },
              { label: 'Top-Load Washing Machine', nextQuestionId: 'q_wm_top_load_spin' }
            ]
          },
          'q_wm_front_load_spin': {
            text: 'Can you rotate the drum easily by hand when the machine is turned off?',
            options: [
              {
                label: 'Yes, drum spins smoothly and silently by hand',
                conclusion: {
                  diagnosis: 'MOTOR_CARBON_BRUSHES_OR_HALL_SENSOR',
                  confidence: 0.88,
                  explanation: 'In universal motor machines, carbon brushes are worn below 10mm. In Direct Drive, Rotor Position Sensor (RPS) is faulty.',
                  actionSteps: ['Check carbon brush length or inspect LG/Samsung Hall sensor 5V pulse train'],
                  parts: ['PRT-CARBON-BRUSHES-SET', 'PRT-RPS-HALL-SENSOR-LG']
                }
              },
              {
                label: 'No, drum feels very stiff, rough, or makes a rumbling roaring sound',
                conclusion: {
                  diagnosis: 'TUB_REAR_BEARINGS_AND_SHAFT_SEAL_FAILURE',
                  confidence: 0.96,
                  explanation: 'The rubber radial lip seal has degraded, allowing caustic detergent water to penetrate the steel ball bearings, causing rust and spalling.',
                  actionSteps: [
                    'Lift inner stainless steel drum rim up and down to check for radial play (>2mm indicates bearing failure)',
                    'Inspect rear tub plastic weld or spider arm for galvanic corrosion fractures'
                  ],
                  parts: ['PRT-BEARINGS-6205-6206', 'PRT-SEAL-RADIAL-LIP']
                }
              }
            ]
          },
          'q_wm_top_load_spin': {
            text: 'Does the pulsator in the bottom spin during agitation, but the outer basket fails to spin on high speed?',
            options: [
              {
                label: 'Yes, agitator turns but whole tub does not engage for spin',
                conclusion: {
                  diagnosis: 'DRAIN_MOTOR_BRAKE_CLUTCH_ACTUATOR_FAIL',
                  confidence: 0.93,
                  explanation: 'The synchronous drain motor actuator cable is not retracting to disengage the mechanical brake band and engage the spin clutch ratchet gear.',
                  actionSteps: [
                    'Inspect drain motor wire linkage under machine during spin mode',
                    'Check resistance of torque motor coil (nominal ~2.2 kOhm)',
                    'Verify clutch ratchet spring and plastic pawl gear'
                  ]
                }
              },
              {
                label: 'Neither agitator nor tub spins; motor hums and belt slips',
                conclusion: {
                  diagnosis: 'DRIVE_BELT_SLACK_OR_START_CAPACITOR',
                  confidence: 0.90,
                  explanation: 'V-belt is loose/worn or motor start capacitor (10-14 uF) has lost rating.',
                  actionSteps: ['Adjust motor bracket tension or replace 12uF AC capacitor']
                }
              }
            ]
          }
        }
      },

      // =======================================================================
      // REFRIGERATOR DECISION TREES
      // =======================================================================
      'FRIDGE_FREEZER_COLD_FRIDGE_WARM': {
        category: 'REFRIGERATOR',
        title: 'Freezer Is Freezing Ice, But Fresh Food Compartment Is Warm',
        startQuestionId: 'q_fridge_evap_frost',
        questions: {
          'q_fridge_evap_frost': {
            text: 'When you remove the back panel inside the freezer, is the aluminum cooling coil encased in a solid block of white frost/ice?',
            options: [
              {
                label: 'Yes, heavy solid frost completely blocking coil fins and fan duct',
                conclusion: {
                  diagnosis: 'AUTO_DEFROST_SYSTEM_FAILURE',
                  confidence: 0.95,
                  explanation: 'One of the automatic defrost components has failed, preventing the bi-daily melting of frost. The ice block has choked the airflow passage to the fresh food section below.',
                  actionSteps: [
                    'Measure defrost heater resistance (glass tube or metal sheath, nominal 200 to 450 ohms)',
                    'Test defrost bi-metal thermostat continuity (must be closed 0 ohms when frozen below -5C)',
                    'Test thermal fuse (must have 0 ohms continuity; if blown open, replace)',
                    'Defrost coil completely with heat gun before reassembly'
                  ],
                  parts: ['PRT-DEFROST-HEATER-GLASS', 'PRT-BIMETAL-DEFROST-STAT', 'PRT-THERMAL-FUSE-72C']
                }
              },
              {
                label: 'No, coil has a light even dusting of frost, but air is not blowing down to fridge',
                nextQuestionId: 'q_fridge_damper'
              }
            ]
          },
          'q_fridge_damper': {
            text: 'Is the motorized air damper baffle between freezer and fridge open, and is the evaporator fan spinning?',
            options: [
              {
                label: 'Fan is spinning, but damper door is stuck closed',
                conclusion: {
                  diagnosis: 'MOTORIZED_AIR_DAMPER_STUCK_CLOSED',
                  confidence: 0.91,
                  explanation: 'The stepper motor damper door gear is broken or frozen in closed position, blocking cold airflow from reaching the fresh food section.',
                  actionSteps: ['Check 12V DC stepper pulses to damper motor', 'Verify damper door mechanical flap moves freely'],
                  parts: ['PRT-DAMPER-MOTOR-ASSY']
                }
              },
              {
                label: 'Damper is open, but evaporator fan is stopped or humming',
                conclusion: {
                  diagnosis: 'EVAPORATOR_FAN_MOTOR_FAILURE',
                  confidence: 0.93,
                  explanation: 'Fan motor bearings have seized or 12V DC supply from main PCB is missing.',
                  actionSteps: ['Spin fan blade by hand', 'Measure 12V DC at fan plug pins', 'Check door switch contact (fan shuts off when door opens)'],
                  parts: ['PRT-FAN-MOTOR-EVAP-12V']
                }
              }
            ]
          }
        }
      },

      // =======================================================================
      // MICROWAVE OVEN DECISION TREES
      // =======================================================================
      'MICROWAVE_NOT_HEATING': {
        category: 'MICROWAVE_OVEN',
        title: 'Microwave Runs, Turntable Turns, But Food Stays Stone Cold',
        startQuestionId: 'q_mw_humming_sound',
        questions: {
          'q_mw_humming_sound': {
            text: 'Do you hear a deep, loud vibrating hum (transformer strain) when heating begins?',
            options: [
              { label: 'Yes, heavy loud buzzing/humming sound starts', nextQuestionId: 'q_mw_hv_diode_cap' },
              { label: 'No, unit runs abnormally quiet, only normal cooling fan sound', nextQuestionId: 'q_mw_primary_power' }
            ]
          },
          'q_mw_hv_diode_cap': {
            text: 'Does the machine emit an electrical burning odor or trip the wall circuit breaker?',
            options: [
              {
                label: 'Yes, trips the MCB breaker immediately after 2 seconds',
                conclusion: {
                  diagnosis: 'HIGH_VOLTAGE_DIODE_OR_CAPACITOR_SHORT',
                  confidence: 0.94,
                  explanation: 'The high-voltage diode (HVM12/CL01-12) has shorted out, or the 1.0uF HV capacitor dielectric has punctured, creating a direct short across the 2100V transformer secondary.',
                  actionSteps: [
                    'Discharge HV capacitor with 100k 10W resistor and insulated pliers before touching',
                    'Test HV diode with a 9V battery in series with DMM (regular DMM diode test cannot overcome 6V threshold)',
                    'Measure HV capacitor resistance (must charge towards infinity; 0 ohms indicates short)',
                    'Replace HV diode and HV capacitor'
                  ],
                  parts: ['PRT-HV-DIODE-12KV', 'PRT-HV-CAP-1UF-2100V']
                }
              },
              {
                label: 'No tripping, just humming loudly without heating water cup',
                conclusion: {
                  diagnosis: 'MAGNETRON_CATHODE_DEPLETION_OR_INTERNAL_SHORT',
                  confidence: 0.92,
                  explanation: 'The magnetron vacuum tube cathode filament has lost emission capability, or internal ceramic insulators have cracked.',
                  actionSteps: [
                    'Measure resistance across magnetron filament terminals F and FA (must be < 0.2 ohms)',
                    'Check insulation from filament to magnetron metal shell (must be infinite > 100 MegaOhms)',
                    'Inspect copper antenna tip for melted brass or carbonization',
                    'Replace magnetron assembly'
                  ],
                  parts: ['PRT-MAGNETRON-2M214']
                }
              }
            ]
          },
          'q_mw_primary_power': {
            text: 'Is 230V AC reaching the primary terminals of the high-voltage transformer?',
            options: [
              {
                label: 'Yes, 230V AC arrives at transformer primary',
                conclusion: {
                  diagnosis: 'HIGH_VOLTAGE_TRANSFORMER_SECONDARY_OPEN',
                  confidence: 0.91,
                  explanation: 'The high-voltage fine-wire secondary winding inside the power transformer is open-circuit.',
                  actionSteps: ['Measure HV secondary winding resistance to transformer frame (nominal 80 to 140 ohms)'],
                  parts: ['PRT-HV-TRANSFORMER-1000W']
                }
              },
              {
                label: 'No, 0V measured at transformer primary terminals',
                conclusion: {
                  diagnosis: 'DOOR_SAFETY_MICROSWITCH_OR_RELAY_OPEN',
                  confidence: 0.96,
                  explanation: 'One of the primary or secondary door interlock microswitches is out of alignment, or main PCB heat relay contacts are burnt.',
                  actionSteps: [
                    'Test all 3 door microswitches (Primary, Monitor, Secondary) for positive click action and 0-ohm continuity',
                    'Inspect plastic door latch hook fingers for wear or cracked tabs',
                    'Check PCB 12V coil relay RY1'
                  ],
                  parts: ['PRT-MICROSWITCH-16A-NC', 'PRT-MICROSWITCH-16A-NO']
                }
              }
            ]
          }
        }
      },

      // =======================================================================
      // RO WATER PURIFIER DECISION TREES
      // =======================================================================
      'RO_WATER_PURIFIER_NO_FLOW': {
        category: 'WATER_PURIFIER',
        title: 'RO Water Purifier Stopped Dispensing Water / Tank Empty',
        startQuestionId: 'q_ro_pump_vibration',
        questions: {
          'q_ro_pump_vibration': {
            text: 'Is the internal 24V/36V DC booster pump vibrating/running when power is turned on?',
            options: [
              { label: 'Yes, booster pump is vibrating continuously', nextQuestionId: 'q_ro_waste_water' },
              { label: 'No, unit is dead silent; pump does not vibrate', nextQuestionId: 'q_ro_smps_power' }
            ]
          },
          'q_ro_waste_water': {
            text: 'Is waste reject water draining out of the reject tube into the sink?',
            options: [
              {
                label: 'Yes, waste water is rushing out rapidly, but zero pure water enters tank',
                conclusion: {
                  diagnosis: 'RO_MEMBRANE_CHOKED_OR_PORE_SCALING',
                  confidence: 0.96,
                  explanation: 'The 0.0001-micron Reverse Osmosis semi-permeable membrane pores are completely choked with calcium carbonate scale and colloidal silica.',
                  actionSteps: [
                    'Measure booster pump head pressure with 150 PSI gauge (must exceed 80 PSIG to overcome osmotic pressure)',
                    'Replace sediment and pre-carbon cartridges to protect new membrane',
                    'Install fresh 75/80 GPD Thin Film Composite (TFC) membrane and replace Flow Restrictor (FR 450/FR 600)'
                  ],
                  parts: ['PRT-MEMBRANE-RO-80GPD', 'PRT-FLOW-RESTRICTOR-450']
                }
              },
              {
                label: 'No reject water at all, and no pure water',
                conclusion: {
                  diagnosis: 'INLET_SOLENOID_VALVE_CLOGGED_OR_SEDIMENT_LOCKED',
                  confidence: 0.93,
                  explanation: 'The 24V DC input solenoid valve (SV) plunger is stuck with silt, or the 5-micron spun polypropylene pre-filter is solid mud.',
                  actionSteps: ['Check pre-filter bowl transparency', 'Verify 24V DC arrives at Solenoid Valve coil terminals', 'Flush SV valve orifice'],
                  parts: ['PRT-SOLENOID-VALVE-24V', 'PRT-SPUN-FILTER-10INCH']
                }
              }
            ]
          },
          'q_ro_smps_power': {
            text: 'Is the green/blue LED on the 24V DC SMPS power adapter glowing?',
            options: [
              {
                label: 'No, SMPS LED is completely off',
                conclusion: {
                  diagnosis: 'POWER_ADAPTER_SMPS_24V_BLOWN',
                  confidence: 0.95,
                  explanation: 'High voltage electrical surge has blown the primary switching MOSFET or fuse in the 24V 2.5A DC power supply.',
                  actionSteps: ['Test 230V AC wall socket with lamp', 'Measure DC output at 2.1mm barrel jack', 'Replace with 24V 2.5A SMPS unit'],
                  parts: ['PRT-SMPS-ADAPTER-24V-2.5A']
                }
              },
              {
                label: 'Yes, SMPS LED is ON, but machine does not turn on',
                conclusion: {
                  diagnosis: 'FLOAT_SWITCH_OR_LOW_PRESSURE_SWITCH_OPEN',
                  confidence: 0.92,
                  explanation: 'The Low Pressure Switch (LPS) is open due to insufficient inlet tap pressure (<0.3 bar), or storage tank magnetic float switch is stuck in the UP/FULL position.',
                  actionSteps: [
                    'Bypass LPS switch terminals momentarily with jumper wire to verify pump starts',
                    'Check storage tank float switch continuity with DMM (must be 0 ohms when tank is empty)',
                    'Ensure overhead loft tank has at least 10 feet head height or install pressure pump'
                  ],
                  parts: ['PRT-LOW-PRESSURE-SWITCH', 'PRT-FLOAT-SWITCH-TANK']
                }
              }
            ]
          }
        }
      },

      // =======================================================================
      // HOME SINE WAVE INVERTER DECISION TREES
      // =======================================================================
      'INVERTER_BACKUP_FAIL': {
        category: 'INVERTER_UPS',
        title: 'Home Inverter Trips Immediately on Power Cut / Low Backup',
        startQuestionId: 'q_inv_mains_charge',
        questions: {
          'q_inv_mains_charge': {
            text: 'Does the inverter indicate "Charging" when mains electricity is ON, and does battery voltage rise to 14.2V?',
            options: [
              { label: 'Yes, charging light glows and battery charges to >13.8V', nextQuestionId: 'q_inv_battery_gravity' },
              { label: 'No, charging light does NOT turn on or stays at 11.5V permanently', nextQuestionId: 'q_inv_charger_scr' }
            ]
          },
          'q_inv_battery_gravity': {
            text: 'When tested with a hydrometer, what is the specific gravity of electrolyte in all 6 battery cells?',
            options: [
              {
                label: 'Specific gravity is below 1.150 (Yellow/Red) even after 12 hours charging',
                conclusion: {
                  diagnosis: 'LEAD_ACID_BATTERY_SULFATION_AND_CAPACITY_LOSS',
                  confidence: 0.96,
                  explanation: 'Hard lead sulfate crystal buildup has permanently passivated the positive lead dioxide plates, causing internal resistance surge and capacity loss.',
                  actionSteps: [
                    'Measure individual cell open-circuit voltages (any cell < 2.0V indicates cell failure)',
                    'Perform desulfation pulse charging or equalize charging cycle at 15.5V for 4 hours',
                    'Replace tubular battery if specific gravity fails to recover above 1.240'
                  ],
                  parts: ['PRT-TUBULAR-BATTERY-150AH']
                }
              },
              {
                label: 'Specific gravity is 1.240 (Green) in all cells, but inverter still trips with "Low Battery" beep under load',
                conclusion: {
                  diagnosis: 'BATTERY_TERMINAL_LEAD_CORROSION_OR_MOSFET_RDS',
                  confidence: 0.91,
                  explanation: 'High-resistance white lead-sulfate crust on battery lugs causes excessive voltage drop under 40A inverter load, triggering low-voltage cutoff.',
                  actionSteps: [
                    'Scrape lead battery posts with wire brush until bright metal is exposed',
                    'Wash terminals with hot baking soda water solution and coat with petroleum jelly',
                    'Torque 10mm brass terminal bolts firmly'
                  ]
                }
              }
            ]
          },
          'q_inv_charger_scr': {
            text: 'Is the rear panel mains input fuse / reset circuit breaker tripped?',
            options: [
              {
                label: 'Yes, rear pop-out reset breaker was tripped',
                conclusion: {
                  diagnosis: 'MAINS_SURGE_BREAKER_TRIPPED',
                  confidence: 0.95,
                  explanation: 'Lightning surge or high mains voltage spike (>280V) triggered the thermal trip breaker.',
                  actionSteps: ['Press rear reset push-button firmly until it clicks in', 'Verify line input voltage']
                }
              },
              {
                label: 'Breaker is fine, but zero charging current enters battery',
                conclusion: {
                  diagnosis: 'CHARGING_SCR_OR_RELAY_DRIVE_FAILURE',
                  confidence: 0.93,
                  explanation: 'The charging thyristor (SCR e.g. TYN616 / 2N6509) or changeover relay driver transistor BC547 on mother board has blown.',
                  actionSteps: [
                    'Measure transformer charging tap secondary AC voltage (nominal 15V-17V AC)',
                    'Test SCR gate trigger voltage from MCU pin',
                    'Replace charging SCR and changeover power relay'
                  ],
                  parts: ['PRT-SCR-TYN616', 'PRT-RELAY-12V-30A-INVERTER']
                }
              }
            ]
          }
        }
      }
    };
  }

  startSession(treeKey) {
    const tree = this.decisionTrees[treeKey];
    if (!tree) {
      return { error: `Decision tree ${treeKey} not found` };
    }

    this.activeSession = {
      treeKey: treeKey,
      currentQuestionId: tree.startQuestionId,
      history: []
    };

    return this.getCurrentQuestion();
  }

  getCurrentQuestion() {
    if (!this.activeSession) return null;
    const tree = this.decisionTrees[this.activeSession.treeKey];
    const q = tree.questions[this.activeSession.currentQuestionId];

    return {
      treeTitle: tree.title,
      category: tree.category,
      questionId: this.activeSession.currentQuestionId,
      questionText: q.text,
      options: q.options.map((opt, idx) => ({
        index: idx,
        label: opt.label,
        hasConclusion: !!opt.conclusion
      }))
    };
  }

  selectOption(optionIndex) {
    if (!this.activeSession) return { error: 'No active session' };
    const tree = this.decisionTrees[this.activeSession.treeKey];
    const q = tree.questions[this.activeSession.currentQuestionId];

    const selectedOpt = q.options[optionIndex];
    if (!selectedOpt) return { error: 'Invalid option index' };

    this.activeSession.history.push({
      questionId: this.activeSession.currentQuestionId,
      questionText: q.text,
      chosenOption: selectedOpt.label
    });

    if (selectedOpt.conclusion) {
      const finalResult = {
        isFinished: true,
        conclusion: selectedOpt.conclusion,
        auditTrail: this.activeSession.history
      };
      this.activeSession = null;
      return finalResult;
    }

    if (selectedOpt.nextQuestionId) {
      this.activeSession.currentQuestionId = selectedOpt.nextQuestionId;
      return {
        isFinished: false,
        nextQuestion: this.getCurrentQuestion()
      };
    }

    return { error: 'Broken decision tree node' };
  }
}

if (typeof window !== 'undefined') {
  window.DiagnosticRulesEngine = DiagnosticRulesEngine;
}
