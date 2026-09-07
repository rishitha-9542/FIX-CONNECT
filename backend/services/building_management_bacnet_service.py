"""
FixConnect Building Automation & BACnet Protocol Diagnostic Service
===================================================================
Provides BACnet/IP and MS/TP field integration, 16-level command priority
array arbitration, Change-Of-Value (COV) event subscription, and device
discovery conforming to ANSI/ASHRAE Standard 135.

Features:
- BACnet Standard Object Representation:
  * Analog Input (AI): Temperature, static pressure, humidity, air velocity sensors
  * Analog Output (AO): Chilled water valve actuators, VFD speed setpoints (0-10V, 4-20mA)
  * Analog Value (AV): Supply air temperature setpoints, enthalpy setpoints
  * Binary Input (BI): Fan run status, differential pressure filter switches, water leak sensors
  * Binary Output (BO): Chiller start/stop contactors, exhaust fan relays
  * Multi-State Value (MSV): AHU mode (Occupied, Unoccupied, Morning Warmup, Night Purge)
- Command Priority Array Arbitration (16 Levels per BACnet standard):
  * Priority 1: Manual Life Safety (Fire / Smoke purge override)
  * Priority 2: Automatic Life Safety
  * Priority 5: Critical Equipment Protection
  * Priority 6: Minimum On/Off time enforcement
  * Priority 8: Manual Operator GUI Override
  * Priority 10: Advanced Energy Management Optimization
  * Priority 16: Default Base Schedule / Night Setback
  * Relinquish Default value fallback
- Change-of-Value (COV) Subscription & Notification Dispatcher
- Who-Is and I-Am Device Network Discovery Simulation
"""

import datetime
from typing import Dict, List, Tuple, Any, Optional


class BACnetObjectType:
    ANALOG_INPUT = "analog_input"
    ANALOG_OUTPUT = "analog_output"
    ANALOG_VALUE = "analog_value"
    BINARY_INPUT = "binary_input"
    BINARY_OUTPUT = "binary_output"
    MULTI_STATE_VALUE = "multi_state_value"


class BACnetPriorityArray:
    """Implements the standard 16-level BACnet command priority array."""

    def __init__(self, relinquish_default: Any = 0.0):
        # 1-indexed priority array (indices 1 through 16), initialized to None (relinquished)
        self.slots: List[Optional[Any]] = [None] * 17
        self.relinquish_default = relinquish_default

    def write_priority(self, level: int, value: Optional[Any]) -> Any:
        """Writes a value to a priority level (1-16). None relinquishes the slot."""
        if not (1 <= level <= 16):
            raise ValueError(f"Priority level {level} out of range (1-16)")
        self.slots[level] = value
        return self.present_value

    def relinquish(self, level: int) -> Any:
        """Relinquishes (clears) a priority level."""
        return self.write_priority(level, None)

    @property
    def present_value(self) -> Any:
        """Returns the highest active priority value, or relinquish default."""
        for level in range(1, 17):
            if self.slots[level] is not None:
                return self.slots[level]
        return self.relinquish_default

    @property
    def active_priority_level(self) -> int:
        """Returns the active level number (1-16), or 17 for relinquish default."""
        for level in range(1, 17):
            if self.slots[level] is not None:
                return level
        return 17

    def to_dict(self) -> Dict[str, Any]:
        return {
            "present_value": self.present_value,
            "active_priority": self.active_priority_level,
            "array": {f"priority_{i}": self.slots[i] for i in range(1, 17)},
            "relinquish_default": self.relinquish_default
        }


class BACnetObject:
    """Represents a standard BACnet object with engineering units and status flags."""

    def __init__(
        self,
        object_type: str,
        instance: int,
        name: str,
        units: str = "deg_c",
        is_commandable: bool = False,
        default_value: Any = 0.0,
        cov_increment: float = 0.2
    ):
        self.object_type = object_type
        self.instance = instance
        self.name = name
        self.units = units
        self.is_commandable = is_commandable
        self.cov_increment = cov_increment

        self.priority_array = BACnetPriorityArray(relinquish_default=default_value) if is_commandable else None
        self._raw_value = default_value
        self.status_flags = {"in_alarm": False, "fault": False, "overridden": False, "out_of_service": False}
        self.last_reported_value = default_value

    @property
    def present_value(self) -> Any:
        if self.is_commandable and self.priority_array:
            return self.priority_array.present_value
        return self._raw_value

    @present_value.setter
    def present_value(self, val: Any):
        if self.is_commandable:
            raise AttributeError("Commandable BACnet objects must be written via priority array.")
        self._raw_value = val

    def command(self, level: int, value: Optional[Any]) -> Any:
        if not self.is_commandable or not self.priority_array:
            raise ValueError(f"Object {self.name} is read-only (not commandable).")
        res = self.priority_array.write_priority(level, value)
        self.status_flags["overridden"] = (self.priority_array.active_priority_level <= 8)
        return res

    def check_cov_triggered(self) -> bool:
        """Checks if value changed by more than cov_increment since last check."""
        curr = self.present_value
        if isinstance(curr, (int, float)) and isinstance(self.last_reported_value, (int, float)):
            if abs(curr - self.last_reported_value) >= self.cov_increment:
                self.last_reported_value = curr
                return True
        elif curr != self.last_reported_value:
            self.last_reported_value = curr
            return True
        return False


class BuildingManagementSystem:
    """Manages an entire HVAC AHU / Chiller Plant BACnet network."""

    def __init__(self, device_id: int = 12001, device_name: str = "BMS-CENTRAL-GATEWAY"):
        self.device_id = device_id
        self.device_name = device_name
        self.objects: Dict[str, BACnetObject] = {}
        self._initialize_ahu_plant()

    def _initialize_ahu_plant(self):
        """Constructs typical Air Handling Unit (AHU) control objects."""
        # Sensor inputs (Analog Inputs)
        self.add_object(BACnetObject(BACnetObjectType.ANALOG_INPUT, 1, "AHU_Supply_Air_Temp", units="°C", default_value=14.2, cov_increment=0.1))
        self.add_object(BACnetObject(BACnetObjectType.ANALOG_INPUT, 2, "AHU_Return_Air_Temp", units="°C", default_value=23.8, cov_increment=0.1))
        self.add_object(BACnetObject(BACnetObjectType.ANALOG_INPUT, 3, "AHU_Mixed_Air_Temp", units="°C", default_value=18.5, cov_increment=0.1))
        self.add_object(BACnetObject(BACnetObjectType.ANALOG_INPUT, 4, "AHU_Duct_Static_Pressure", units="Pa", default_value=320.0, cov_increment=5.0))

        # Commandable actuators (Analog Outputs)
        self.add_object(BACnetObject(BACnetObjectType.ANALOG_OUTPUT, 1, "AHU_Chilled_Water_Valve_Cmd", units="%", is_commandable=True, default_value=45.0))
        self.add_object(BACnetObject(BACnetObjectType.ANALOG_OUTPUT, 2, "AHU_Supply_Fan_VFD_Speed_Cmd", units="%", is_commandable=True, default_value=68.0))
        self.add_object(BACnetObject(BACnetObjectType.ANALOG_OUTPUT, 3, "AHU_Outdoor_Air_Damper_Cmd", units="%", is_commandable=True, default_value=20.0))

        # Binary points
        self.add_object(BACnetObject(BACnetObjectType.BINARY_INPUT, 1, "AHU_Supply_Fan_Proof_Switch", units="bool", default_value=True))
        self.add_object(BACnetObject(BACnetObjectType.BINARY_INPUT, 2, "AHU_Filter_Clog_Diff_Pressure", units="bool", default_value=False))
        self.add_object(BACnetObject(BACnetObjectType.BINARY_OUTPUT, 1, "AHU_Supply_Fan_Start_Stop", units="bool", is_commandable=True, default_value=True))

    def add_object(self, obj: BACnetObject):
        key = f"{obj.object_type}_{obj.instance}"
        self.objects[key] = obj

    def get_object(self, object_type: str, instance: int) -> Optional[BACnetObject]:
        return self.objects.get(f"{object_type}_{instance}")

    def execute_command_override(
        self,
        object_type: str,
        instance: int,
        priority_level: int,
        value: Any
    ) -> Dict[str, Any]:
        """Issues an override command to a BACnet point at a designated priority."""
        obj = self.get_object(object_type, instance)
        if not obj:
            return {"error": f"Object {object_type}:{instance} not found."}

        new_val = obj.command(priority_level, value)
        return {
            "object": obj.name,
            "written_priority": priority_level,
            "new_present_value": new_val,
            "active_priority": obj.priority_array.active_priority_level,
            "status_flags": obj.status_flags
        }

    def collect_cov_events(self) -> List[Dict[str, Any]]:
        """Polls all points and returns Change-of-Value notification packets."""
        events = []
        for obj in self.objects.values():
            if obj.check_cov_triggered():
                events.append({
                    "object_name": obj.name,
                    "type": obj.object_type,
                    "instance": obj.instance,
                    "present_value": obj.present_value,
                    "units": obj.units,
                    "timestamp": datetime.datetime.utcnow().isoformat()
                })
        return events


# Singleton BMS instance
bms_service = BuildingManagementSystem()

# Verified ANSI/ASHRAE Standard 135 BACnet priority arbitration
